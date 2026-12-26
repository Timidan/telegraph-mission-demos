"""Resolve an explicit men's football result from completed OpenFootball archives."""
from datetime import date
from functools import lru_cache
import json
import re
import unicodedata
from urllib.request import Request, urlopen

EXAMPLE = {"event": "Did Argentina win the 2022 World Cup final?"}
_BASE = "https://raw.githubusercontent.com/openfootball/"
_LEAGUES = {"premier league": ("en", "English Premier League"),
            "la liga": ("es", "Spain Primera División"), "bundesliga": ("de", "Deutsche Bundesliga"),
            "serie a": ("it", "Italian Serie A"), "ligue 1": ("fr", "French Ligue 1")}
_CUP = r"(?:fifa )?(?:men's )?world cup"
_TEAM = r"([\wÀ-ž.' &-]{2,55}?)"
_PAIR = _TEAM + r" (beat|defeat|draw with|win against) " + _TEAM
_ALIASES = {"united states": "usa", "man utd": "manchester united", "man united": "manchester united",
            "man city": "manchester city", "psg": "paris saint-germain",
            "inter milan": "internazionale milano", "bayern munich": "bayern munchen"}


def _name(value):
    value = "".join(c for c in unicodedata.normalize("NFKD", value.casefold()) if not unicodedata.combining(c))
    value = re.sub(r"^(?:fc|afc) | (?:fc|cf)$", "", value)
    return _ALIASES.get(value, value)


@lru_cache(maxsize=24)
def _matches(url, competition):
    req = Request(url, headers={"User-Agent": "Telegraph-OpenFootball-Results/1.0"})
    with urlopen(req, timeout=8) as response:
        data = json.loads(response.read(1_000_000))
    if (not isinstance(data, dict) or data.get("name") != competition or not isinstance(data.get("matches"), list)
            or not all(isinstance(m, dict) and all(isinstance(m.get(k), str) and m[k] for k in ("date", "team1", "team2"))
                       for m in data["matches"])):
        raise ValueError("Unexpected competition archive.")
    return data["matches"]


def _goals(score):
    if not isinstance(score, list) or len(score) != 2 or any(type(n) is not int or n < 0 for n in score):
        raise ValueError("Missing a settled two-team score.")
    return score


def _settle(match, knockout):
    record = match.get("score")
    if isinstance(record, list):  # Older OpenFootball matches sometimes use a plain full-time pair.
        record = {"ft": record}
    if not isinstance(record, dict):
        raise ValueError("No completed fixture.")
    goals = _goals(record.get("ft"))
    scores = {"regulation": goals}
    for k, phase in (("et", "after_extra_time"), ("p", "shootout")):
        if k in record:
            if not knockout or goals[0] != goals[1] or (k == "p" and "et" not in record):
                raise ValueError("Inconsistent knockout score.")
            next_score = _goals(record[k])
            if k == "et" and min(next_score) < goals[0]:
                raise ValueError("Extra-time total precedes regulation score.")
            goals = scores[phase] = next_score
    if goals[0] == goals[1]:
        if knockout:
            raise ValueError("No knockout winner recorded.")
        return None, scores
    return match["team1" if goals[0] > goals[1] else "team2"], scores


def solve(event=None, **extra):
    if extra or not isinstance(event, str) or len(event.encode()) > 256:
        raise ValueError("Supply a short football result question.")
    q = " ".join(event.casefold().split()).removesuffix("?").replace("english premier league", "premier league")
    q = re.sub(rf"\b({_CUP}) (\d{{4}})\b", r"\2 \1", q)
    final = re.fullmatch(rf"did {_TEAM} win (?:the )?(\d{{4}}) {_CUP}(?: final)?", q)
    cup = re.fullmatch(rf"did {_PAIR} (?:in|at) (?:the )?(\d{{4}}) {_CUP}( final)?", q)
    league = re.fullmatch(rf"did {_PAIR} in (?:the )?({'|'.join(_LEAGUES)}) on (\d{{4}}-\d\d-\d\d)", q)
    if final or cup:
        year = int(final[2] if final else cup[4])
        if year not in range(2002, 2027, 4):
            raise ValueError("Use an archived men's World Cup from 2002 to 2026.")
        competition = f"World Cup {year}"
        url = f"{_BASE}worldcup.json/master/{year}/worldcup.json"
        matches = _matches(url, competition)
        candidates = [m for m in matches if m.get("round") == "Final"] if final or cup[5] else matches
    elif league:
        day = date.fromisoformat(league[5])
        season = day.year if day.month >= 7 else day.year - 1
        if season not in (2023, 2024, 2025):
            raise ValueError("Use the 2023/24 to 2025/26 league seasons.")
        code, name = _LEAGUES[league[4]]
        competition = f"{name} {season}/{str(season + 1)[-2:]}"
        url = f"{_BASE}football.json/master/{season}-{str(season + 1)[-2:]}/{code}.1.json"
        matches = _matches(url, competition)
        candidates = [m for m in matches if m.get("date") == day.isoformat()]
    else:
        raise ValueError("Ask who won a World Cup, or e.g. Did Arsenal beat Chelsea in the Premier League on 2025-03-16?")

    subject = _name((final or cup or league)[1])
    if final:
        if not any(subject in {_name(m["team1"]), _name(m["team2"])} for m in matches):
            raise ValueError("Unknown entrant for that tournament.")
    else:
        opponent = _name((cup or league)[3])
        candidates = [m for m in candidates if subject != opponent and
                      {_name(m["team1"]), _name(m["team2"])} == {subject, opponent}]
    if len(candidates) != 1:
        raise ValueError("No unique fixture matches this question.")
    match = candidates[0]
    if date.fromisoformat(match["date"]) >= date.today():
        raise ValueError("Only past fixtures can be resolved.")
    winner, scores = _settle(match, bool(final or cup) and not match.get("group"))
    draw_question = not final and (cup or league)[2] == "draw with"
    yes = winner is None if draw_question else winner is not None and _name(winner) == subject
    result = {"event": event, "outcome": "yes" if yes else "no", "resolved_yes": yes,
              "resolved_at": match["date"], "sources": [url], "competition": competition,
              "teams": [match["team1"], match["team2"]], "scores": scores,
              "attribution": "OpenFootball, CC0 1.0",
              "basis": "Completed match including any extra time and shootout."}
    if winner:
        result["winner"] = winner
    return result
