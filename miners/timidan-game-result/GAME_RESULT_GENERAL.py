"""Resolve one dated final recap or a completed fixture from its league's scoreboard."""
from datetime import date, datetime
import json
import re
from public_data import fetch
from market_public import FEEDS, get
from zoneinfo import ZoneInfo

FEEDS["espn_scoreboard"]=("site.api.espn.com",1_800_000,3600)

EXAMPLE = {"game":"NHL Oilers at Panthers 2024-06-24"}

_DAY = re.compile(r"\b(?:\d{4}-\d\d-\d\d|\d{1,2} [A-Za-z]{3,9} \d{4}|[A-Za-z]{3,9} \d{1,2},? \d{4})\b")
_SCORE = re.compile(r"(?<![\d-])(\d{1,4})\s*[-–—]\s*(\d{1,4})(?![\d-])")
_ROLE = r"(?i:visiting|visitors?|away|road|hosts?|hosting|home)"
_NAME = r"[A-Z0-9][\w&'’.-]*(?: (?:of |and )?[A-Z0-9][\w&'’.-]*){0,5}"
_TEAM = rf"(?i:the )?(?:({_ROLE}) )?({_NAME})(?: \(({_ROLE})\))?"
_OUTCOME = re.compile(r"(?i:\b(beat|defeated|edged|topped|won against|won over|lost to)\b)")


def _parse_day(raw):
    for fmt in ("%Y-%m-%d","%d %B %Y","%d %b %Y","%B %d %Y","%b %d %Y"):
        try:
            return datetime.strptime(raw.replace(",",""),fmt).date()
        except ValueError:
            continue
    raise ValueError("Invalid game date.")


def _recap(game):
    text = " ".join(game.split())
    if len(text)>1200 or re.search(r"\b(?:live|in progress|half[ -]?time|quarter|period|remaining|"
                                     r"(?:first|second) half|(?:minutes?|seconds?) left|predicted|prediction|"
                                     r"forecast|would|could|will|might|can|if|not|postponed|cancelled|abandoned)\b",text,re.I):
        raise ValueError("Require a completed, unambiguous result.")
    dates = _DAY.findall(text)
    if len(dates)!=1:
        raise ValueError("Provide one unambiguous game date.")
    day=_parse_day(dates[0])
    if day>date.today():
        raise ValueError("A future fixture is not a final result.")
    text=text.replace(dates[0]," ")
    outcomes=list(_OUTCOME.finditer(text))
    scores=list(_SCORE.finditer(text))
    if len(outcomes)!=1 or not scores or len(scores)>2 or "?" in text[outcomes[0].end():]:
        raise ValueError("Provide one decisive game and final score.")
    if len(scores)==2:
        extra=scores[1]
        tail=text[scores[0].end():]
        if (extra[1]!=extra[2] or not re.search(r"\b(?:tie|tied|level)\b",tail,re.I)
                or not re.search(r"\b(?:after|following|regulation)\b",tail,re.I)):
            raise ValueError("Competing scores in the recap.")
    result,score=outcomes[0],scores[0]
    before=text[:result.start()].strip()
    after=text[result.end():score.start()].strip().rstrip(",")
    left=re.search(rf"(?:^|[.:?!,] |(?i:says |reported |that |the )|(?={_ROLE} )){_TEAM}$",before)
    right=re.fullmatch(_TEAM,after)
    if not left or not right or any(t[1] and t[3] for t in (left,right)):
        raise ValueError("Identify both teams and the home or visiting side.")
    def side(t):
        role=t[1] or t[3]
        if role:
            return role.lower() in {"host","hosts","hosting","home"}
    first,second=side(left),side(right)
    if first==second or left[2].casefold()==right[2].casefold():
        raise ValueError("Home and away roles are ambiguous.")
    a,b=int(score[1]),int(score[2])
    if max(a,b)>1000 or a==b or (a<b)!=(result[1].lower()=="lost to"):
        raise ValueError("Final score conflicts with the reported winner.")
    home=first if first is not None else not second
    return dict(home_team=left[2] if home else right[2],away_team=right[2] if home else left[2],
                home_score=a if home else b,away_score=b if home else a,
                winner=left[2] if a>b else right[2],date=day.isoformat())


_LEAGUES={"nba":"basketball/nba","nfl":"football/nfl","premier league":"soccer/eng.1",
          "epl":"soccer/eng.1","fa cup":"soccer/eng.fa","uefa champions league":"soccer/uefa.champions",
          "uefa europa league":"soccer/uefa.europa","uefa euro":"soccer/uefa.euro",
          "fifa world cup":"soccer/fifa.world","fifa women's world cup":"soccer/fifa.wwc"}


def _scoreboard(game):
    text=" ".join(game.split())
    # Resolve the date before splitting fields. English month-first dates contain a comma.
    extra=re.search(r",\s*including extra time$",text,re.I)
    if extra:
        text=text[:extra.start()]
    dated=re.fullmatch(r"(.+?)( on |,\s*)("+_DAY.pattern+r")(?:,\s*(.+))?",text,re.I)
    if dated:
        title,separator,stamp,tail=dated.groups()
        if tail and separator.lower()!=" on ":
            return None
        if tail:
            title+=f", {tail}"
        elif "," not in title:
            title=re.sub(r" in the ",", ",title,count=1,flags=re.I)
        text=f"{title}, {_parse_day(stamp).isoformat()}"
    fields=re.split(r"\s*,\s*",text)
    stage=number=edition=city=bowl=None
    if len(fields)==3:
        event,pair,raw=fields
        if re.search(r" (?:at|@|vs?\.?) ",event,re.I):
            event,pair=pair,event
        if venue:=re.fullmatch(r"(.+) in ([A-Za-z .'-]+)",pair,re.I):
            pair,city=venue.groups()
        event=re.sub(r"^Game ([1-7]) of (?:the )?(.+)$",r"\2 Game \1",event,flags=re.I)
        event=event.replace("’","'")
        if championship:=re.fullmatch(r"(?:NFL )?(Super Bowl [IVXLCDM]+)",event,re.I):
            bowl=championship[1]
            event="NFL"
        event=re.sub(r"\b(quarter|semi)[ -]?finals?\b",r"\1finals",event,flags=re.I)
        event=re.sub(r"^(\d{4}) (.+? (?:semi|quarter)?finals?)( game [1-7])?$",r"\2 \1\3",event,flags=re.I)
        event=re.sub(r"^(.+) (\d{4}) ((?:semi|quarter)?finals?)$",r"\1 \3 \2",event,flags=re.I)
        label=re.fullmatch(r"("+"|".join(_LEAGUES)+r")(?: (finals?|semifinals|quarterfinals))?(?: (\d{4}))?(?: game ([1-7]))?",event,re.I)
        if not label:
            return None
        league,stage,year,number=label.groups()
        if stage:
            stage=stage.lower()
            if stage=="finals":
                stage="final"
            if stage!="final" and not _LEAGUES[league.lower()].startswith("soccer/"):
                raise ValueError("Competition does not use this stage.")
        # EURO editions can be played in a later calendar year.
        if league.lower()=="uefa euro":
            edition,year=year,None
        if year and raw[:4]!=year or number and not (stage and league.lower()=="nba"):
            raise ValueError("Fixture date or game number conflicts with the competition.")
        text=f"{league} {pair} {raw}"
    query=re.fullmatch(r"("+"|".join(_LEAGUES)+r") (.+?) (at|@|vs?\.?) (.+?)[, ]+(\d{4}-\d\d-\d\d)", text, re.I)
    if not query:
        return None
    league,left,sep,right,raw=query.groups()
    day=date.fromisoformat(raw)
    if day>date.today():
        raise ValueError("A future fixture has no final score.")
    path=_LEAGUES[league.lower()]
    data=get("espn_scoreboard","/apis/site/v2/sports/"+path+"/scoreboard?dates="+day.strftime("%Y%m%d"))
    zone=ZoneInfo("Europe/London" if path.startswith("soccer/") else "America/New_York")
    def named(t, label):
        return label.casefold() in {v.casefold() for k in ('name','displayName','shortDisplayName','abbreviation')
                                    if (v:=t['team'].get(k))}
    games=[]
    for event in data.get("events",[]):
        if edition and str(event.get("season",{}).get("year"))!=edition:
            continue
        start=datetime.fromisoformat(event["date"].replace("Z","+00:00"))
        if not start.tzinfo or start.astimezone(zone).date()!=day:
            continue
        for match in event["competitions"]:
            if match['status']['type'].get('completed') is not True:
                continue
            if city and match.get("venue",{}).get("address",{}).get("city","").casefold()!=city.casefold():
                continue
            if extra and match["status"]["type"].get("name") not in {"STATUS_FINAL_AET","STATUS_FINAL_PEN"}:
                continue
            if bowl and not any(n.get("headline","").casefold()==bowl.casefold() for n in match.get("notes",[])):
                continue
            if stage:
                if league.lower()=="nba":
                    game_no=number or "[1-7]"
                    if not any(re.fullmatch("NBA Finals - Game "+game_no,n.get("headline",""),re.I)
                               for n in match.get("notes",[])):
                        continue
                elif event.get("season",{}).get("slug")!=stage:
                    continue
            teams={t['homeAway']:t for t in match['competitors']}
            if len(match['competitors'])!=2 or set(teams)!={'home','away'}:
                continue
            h,v=teams['home'],teams['away']
            if (named(h,right) and named(v,left)) or (sep.lower().startswith('v') and named(h,left) and named(v,right)):
                games.append((h,v))
    if len(games)!=1:
        raise ValueError("One complete fixture with matching sides is required.")
    h,v=games[0]
    a,b=int(h['score']),int(v['score'])
    if not 0<=min(a,b)<=max(a,b)<=1000:
        raise ValueError("Invalid score.")
    out=dict(home_team=h['team']['displayName'],away_team=v['team']['displayName'],
             home_score=a,away_score=b,date=raw)
    if a!=b:
        out['winner']=out['home_team'] if a>b else out['away_team']
    elif 'shootoutScore' in h or 'shootoutScore' in v:
        hs,vs=h.get('shootoutScore'),v.get('shootoutScore')
        if (type(hs)!=int or type(vs)!=int or min(hs,vs)<0 or hs==vs or
            h.get('winner') is not (hs>vs) or v.get('winner') is not (vs>hs)):
            raise ValueError("Inconsistent penalty result.")
        out['winner']=out['home_team'] if hs>vs else out['away_team']
    return out


def solve(game):
    result=_scoreboard(game)
    if result is not None:
        return result
    if _OUTCOME.search(game):
        return _recap(game)
    if game.count(",")>=2:
        raise ValueError("Unrecognized competition or fixture.")
    request = re.fullmatch(r"(?:NHL +)?(.+?) +(at|@|vs\.?|v\.?) +(.+?)[, ]+(\d{4}-\d\d-\d\d)",game.strip(),re.I)
    if not request:
        raise ValueError("Expected NHL visitors at hosts YYYY-MM-DD")
    a, mode, b, raw = request.groups()
    day = date.fromisoformat(raw).isoformat()
    data = json.loads(fetch("api-web.nhle.com","/v1/schedule/"+day))
    def full(team):
        return team["placeName"]["default"]+" "+team["commonName"]["default"]
    def named(team, label):
        return label.casefold() in {s.casefold() for s in (full(team),team["abbrev"],team["commonName"]["default"])}
    matches = []
    for row in data["gameWeek"]:
        if row["date"] != day:
            continue
        for g in row["games"]:
            h, v = g["homeTeam"],g["awayTeam"]
            if ((named(h,b) and named(v,a)) or
                    (mode.lower().startswith("v") and named(h,a) and named(v,b))):
                matches.append(g)
    if len(matches)!=1 or matches[0]["gameState"] not in ("OFF","FINAL"):
        raise ValueError("One completed match required")
    h,v = matches[0]["homeTeam"],matches[0]["awayTeam"]
    if any(type(t.get("score"))!=int for t in (h,v)) or h["score"] == v["score"]:
        raise ValueError("No decisive result")
    return dict(home_team=full(h),away_team=full(v),home_score=h["score"],away_score=v["score"],
                winner=full(h if h["score"] > v["score"] else v),date=day)
