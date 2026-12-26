"""Dated headcounts from Wikidata (CC0) and linked English Wikipedia revisions.
https://www.wikidata.org/wiki/Wikidata:Licensing
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from decimal import Decimal
from html import unescape
import json
import re
import time
from urllib.parse import urlencode, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

EXAMPLE = {"company": "Apple Inc."}
_API = "https://www.wikidata.org/w/api.php?"
_AGENT = "S2P2CompanyLookup/0.2 (https://sanctions.eval.timidan.xyz) Python-urllib"
_DOMAIN = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _read(url, deadline, limit=6_000_000):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("Company data request budget exhausted")
    req = Request(url, headers={"User-Agent": _AGENT})
    with build_opener(_NoRedirect).open(req, timeout=min(remaining, 10)) as response:
        payload = response.read(limit+1)
    if len(payload) > limit:
        raise ValueError("Public source response exceeded the lookup limit.")
    return payload


def _api(deadline, *, wikipedia=False, **query):
    url = "https://en.wikipedia.org/w/api.php?" if wikipedia else _API
    body = json.loads(_read(url + urlencode(dict(format="json", **query)), deadline))
    if "error" in body:
        raise OSError("The public data source could not complete the lookup.")
    return body


def _claims(entity, prop):
    for claim in entity.get("claims", {}).get(prop, []):
        if claim.get("rank") == "deprecated" or "P582" in claim.get("qualifiers", {}):
            continue
        value = claim["mainsnak"].get("datavalue", {}).get("value")
        if value is not None:
            yield value, claim


def _latest_count(entity):
    snapshots = {}
    for count, claim in _claims(entity, "P1128"):
        dates = claim.get("qualifiers", {}).get("P585", [])
        if len(dates) != 1 or count.get("unit") != "1":
            continue
        when = dates[0].get("datavalue", {}).get("value", {})
        width = {9: 4, 10: 7, 11: 10}.get(when.get("precision"))
        amount = count.get("amount", "")
        if not width or not when.get("time", "").startswith("+") or not re.fullmatch(r"[+]?\d{1,9}", amount):
            continue
        if int(amount) <= 100_000_000 and when["time"][1:width + 1] <= date.today().isoformat():
            snapshots.setdefault(when["time"][1:width + 1], set()).add(int(amount))
    if not snapshots:
        return None
    latest = max(snapshots)
    if len(snapshots[latest]) != 1:
        raise ValueError("Conflicting employee counts on the latest reporting date.")
    return next(iter(snapshots[latest])), latest


def _name(text):
    return " ".join(text.casefold().replace(",", " ").split()).rstrip(".")


def _brand(text):
    return re.sub(r",? (?:inc|ltd|llc|corp|corporation|plc|limited|incorporated|co|company)$", "", _name(text)).removeprefix("the ")


def _domains(entity):
    # Prefer Wikidata's chosen site, then the one explicitly scoped to the company's country.
    countries = set(_related(entity, "P17"))
    hosts = {}
    for url, claim in _claims(entity, "P856"):
        parsed = urlsplit(url)
        host = (parsed.hostname or "").removeprefix("www.")
        if parsed.scheme in ("https", "http") and _DOMAIN.fullmatch(host):
            areas = claim.get("qualifiers", {}).get("P1001", [])
            home = any(a.get("datavalue", {}).get("value", {}).get("id") in countries for a in areas)
            priority = 2 if claim["rank"] == "preferred" else int(home)
            hosts[host] = max(hosts.get(host, 0), priority)
    return hosts


def _related(entity, prop):
    claims = list(_claims(entity, prop))
    preferred = [v for v, c in claims if c.get("rank") == "preferred"]
    return sorted({v["id"] for v in preferred or [v for v, _ in claims]})


def _tickers(entity, exchange=None):
    market = {"NASDAQ": "Q82059", "NYSE": "Q13677"}.get(exchange)
    return {s["datavalue"]["value"] for v, claim in _claims(entity, "P414")
            if not market or v["id"] == market
            for s in claim.get("qualifiers", {}).get("P249", []) if "datavalue" in s}


def _infobox(text):
    """Accept only a single, explicitly dated total in a company infobox."""
    text = re.sub(r"<!--.*?-->|<ref\b[^>]*?/>|<ref\b[^>]*>.*?</ref\s*>", "", text, flags=re.I | re.S)
    boxes = re.findall(r"\{\{\s*infobox[ _]+(?:company|organization)\b", text, re.I)
    if len(boxes) != 1:
        return None
    counts = re.findall(r"^\|[ \t]*num_employees[ \t]*=(.*)$", text, re.M | re.I)
    years = re.findall(r"^\|[ \t]*num_employees_year[ \t]*=(.*)$", text, re.M | re.I)
    if len(counts) != 1 or len(years) > 1:
        return None
    value = re.fullmatch(r"(?:\{\{(?:increase|decrease|steady)\}\}\s*)?"
                         r"(\d{1,3}(?:,\d{3})+|\d+)(?:\s*\((\d{4})\))?", counts[0].strip(), re.I)
    if not value:
        return None
    dates = {y.strip() for y in years if y.strip()}
    if value[2]:
        dates.add(value[2])
    if len(dates) != 1:
        return None
    year = dates.pop()
    if not re.fullmatch(r"(?:19|20)\d\d", year) or int(year) > date.today().year:
        return None
    amount = value[1].replace(",", "")
    if len(amount) <= 9 and int(amount) <= 100_000_000:
        return int(amount), year


def _issuer(entity, deadline):
    ciks = {v for v, _ in _claims(entity, "P5531") if re.fullmatch(r"[0-9]{10}", v)}
    if len(ciks) != 1:
        return None
    cik = ciks.pop()
    issuer = json.loads(_read(f"https://data.sec.gov/submissions/CIK{cik}.json", deadline))
    names = [entity["labels"]["en"]["value"], *(v["text"] for v, _ in _claims(entity, "P1448"))]
    if str(issuer["cik"]).zfill(10) != cik:
        return None
    if _brand(issuer["name"].rstrip("/")) not in {_brand(n) for n in names}:
        if not _tickers(entity).intersection(issuer["tickers"]):
            return None
    return issuer


def _earnings(entity, deadline, issuer=None):
    """Check at most the latest earnings release and annual report for one issuer."""
    issuer = issuer or _issuer(entity, deadline)
    if not issuer:
        return None
    cik = str(issuer["cik"]).zfill(10)
    rows = issuer["filings"]["recent"]
    seen = set()
    for i, form in enumerate(rows["form"]):
        if form == "8-K" and "2.02" in rows["items"][i].split(","):
            kind = "release"
        elif form in ("10-K", "20-F"):
            kind = "annual"
        else:
            continue
        if kind in seen:
            continue
        seen.add(kind)
        try:
            report = _reported_total(cik, rows, i, kind, deadline, _brand(issuer["name"].rstrip("/")))
        except (OSError, ValueError):
            if kind != "release":
                raise
            continue
        if report:
            return report
        if len(seen) == 2:
            break


def _workforce(text, subject, stamp, count, fiscal, period):
    """Read dated, issuer-level employment clauses and check what each number covers."""
    when = r"(?:as of|at|on) " + stamp
    if fiscal:
        when += r"|(?:at|as of) (?:the )?end of fiscal (?:year )?" + fiscal + r"\b"
    if period.startswith("December 31, "):
        when += r"|(?:at|as of) (?:the )?end of " + period[-4:] + r"\b"
    amount = r"((?:approximately|about|around|roughly) )?"
    worker = r"(?:employees|team members|associates|people|workers)"
    # A single number may cover several categories, but a full-time-only count is partial.
    all_types = r"(?:full[- ]time(?:,| and) part[- ]time(?:,? and (?:seasonal|temporary))? )?"
    # A count after a country breakdown needs an explicit total and global scope.
    international = r"(?:have|had) employees in \d{1,3} countries,? with a total of (?=[\d,]+ employees (?:working )?(?:worldwide|globally)[.,;])"
    start = r"\b(?:" + when + r") ?,? " + subject + r" (?:(?:employed|had) |" + international + ")"
    clause = start + amount + count + " (?:total )?" + all_types + r"(?:active )?" + worker + r"\b"
    worldwide = r" (?:working )?(?:globally|worldwide|around the (?:world|globe))(?=[.,;]| and [\d,]+ contract workers\.)"
    scope = (r"(?:\.|, (?:of whom|of which|including|consisting of|none of whom)\b|(?:,| and they are) (?:categorized|broken down) as follows:|"
             r", (?:substantially|nearly) all of whom (?:are|were) full[- ]time employees\.|"
             r", an? (?:increase|decrease) of \d+(?:\.\d+)?% (?:versus|from|compared (?:to|with)) the (?:prior|previous) year\b|"
             r" (?:located )?in (?:[1-9]\d{0,2}|two|three|four|five|six|seven|eight|nine|ten) countries(?: and territories)?[.,;]|"
             + worldwide + ")")
    region = r"(?:Africa|Asia|Australia|Europe|North America|South America|Oceania)"
    distribution = r" located primarily in " + region + r"(?:, " + region + r"){0,5},? and " + region + r"\."
    # A country list is partial unless the filing independently identifies it as the full footprint.
    places = r"(?:the )?(?:[A-Z]\.){2,3}|(?:the )?[A-Z][a-z]+(?: [A-Z][a-z]+){0,2}"
    coverage = re.findall(r"\bWe (?:have operations|operate) in ((?:" + places + ") and (?:" + places + r"))\.", text)
    exact, estimates = set(), set()
    for match in re.finditer(clause, text, re.I):
        date_text, estimate, number = match.groups()
        tail = text[match.end():match.end()+180]
        if re.match(r", of (?:which|whom) \d+%", tail, re.I):
            shares = re.findall(r"\b(\d+)%", tail.split(". ")[0])
            if len(shares) < 2 or sum(map(int, shares)) != 100:
                continue
        if re.match(scope, tail, re.I) or re.match(distribution, tail, re.I) or (
                len(set(coverage)) == 1 and tail.startswith(" in " + coverage[0] + ".") and
                not re.search(r"\bwe also (?:have operations|operate) in\b", text, re.I)):
            (estimates if estimate else exact).add((date_text or period, int(number.replace(",", ""))))
    # Ignore an estimate only if an exact count on the same date rounds to it.
    for day, n in exact:
        yield day, str(n)
        for unit in (10, 100, 1000):
            estimates.discard((day, (n + unit // 2) // unit * unit))
    for day, n in estimates:
        yield day, str(n)


def _reported_total(cik, rows, index, kind, deadline, brand):
    number, doc = rows["accessionNumber"][index], rows["primaryDocument"][index]
    if not re.fullmatch(r"\d{10}-\d\d-\d{6}", number) or not re.fullmatch(r"[\w.-]+\.html?", doc):
        return None
    base = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{number.replace('-', '')}/"
    url = base + doc
    if kind == "release":
        filing = _read(url, deadline).decode(errors="replace")
        exhibits = set(re.findall(r'''href=["']([\w.-]*ex(?:hibit)?[-_.]?99[-_.]?1[\w.-]*\.html?)["']''', filing, re.I))
        if len(exhibits) != 1:
            return None
        url = base + exhibits.pop()
    raw = _read(url, deadline, 10_000_000).decode(errors="replace")
    text = " ".join(unescape(re.sub("<[^>]*>", " ", raw)).split())
    # Inline SEC markup can split the last letter and separate the date comma.
    text = re.sub(r"\bapproximatel y (?=\d)", "approximately ", text, flags=re.I)
    stamp = r"([A-Z][a-z]+ \d{1,2}, 20\d\d)"
    count = r"(\d{1,3}(?:,\d{3})+|\d{1,8})\b"
    # Never treat a department or regional headcount as the issuer's total.
    total = r"(?:^|[.!?•]\s+|headcount\s+[–—-]\s+)(?:our |total |global ){0,2}headcount "
    matches = re.findall(total + "as of " + stamp + " was " + count, text, re.I)
    matches += [(d, n) for n, d in re.findall(total + "was " + count + " as of " + stamp, text, re.I)]
    subject = r"(?:we|the company|" + re.escape(brand) + r")"
    # A filing may define a short issuer name alongside "we" for its consolidated group.
    alias = re.search(re.escape(brand) + r',? (?:inc|corp)\., [^.;]{1,65}together with its subsidiaries \([“"]([\w&-]+),[”"] [“"]we,[”"]', text, re.I)
    if alias and brand.startswith(alias[1].casefold() + " "):
        subject = "(?:" + subject + "|" + re.escape(alias[1]) + ")"
    workforce = subject + r" (?:employed|had) (?:(?:approximately|about) )?" + count
    worldwide = r" (?:employees|people) (?:globally|worldwide|around the globe(?=[.,;]))\b"
    fiscal, period = "", ""
    if kind == "annual":
        period = date.fromisoformat(rows["reportDate"][index]).strftime("%B %d, %Y")
        # Fiscal labels can name either end of the period. Use the issuer's own cover.
        labels = set(re.findall(r'<ix:nonNumeric[^>]*name="dei:DocumentFiscalYearFocus"[^>]*>\s*(20\d\d)\s*</ix:nonNumeric>', raw, re.I))
        if len(labels) == 1:
            fiscal = labels.pop()
    matches.extend(_workforce(text, subject, stamp, count, fiscal, period))
    combined = []
    if kind == "annual":
        # Require a dated workforce section, the issuer, two disjoint groups and matching units.
        short = brand.removesuffix(" companies").replace("'", "").replace("’", "")
        name = re.escape(short[:-1]) + "['’]?s" if short.endswith("s") else re.escape(short)
        groups = (r"\b(?:our workforce|our people|human capital|employees) as of " + stamp +
                  r", (?:" + subject + "|" + name + r") (?:employed|had) (?:approximately|about) " + count +
                  r" (regular )?full[- ]time (?P<unit>employees|associates) and (?:(?:approximately|about) )?" + count +
                  r" part[- ]time( and temporary)? (?P=unit)(?: worldwide| globally| in facilities located in \d+ (?:major )?(?:regions|countries)"
                  r"|, primarily in [\w -]+ and [\w -]+)?\.")
        for when, regular, qualified, _, other, temporary in re.findall(groups, text, re.I):
            if temporary and not qualified:
                continue
            combined.append((when, str(int(regular.replace(",", "")) + int(other.replace(",", "")))))
        matches.extend(combined)
        issuer = re.escape(brand)
        matches += re.findall(r"\bas of " + stamp + r", (?:our|" + issuer +
                              r"['’]s) total workforce was (?:approximately )?" + count + r"(?= with |[.,;])", text, re.I)
        fiscal_end = date.fromisoformat(rows["reportDate"][index])
        for n, year in re.findall(r"\bthe company employed (?:approximately )?" + count +
                                  r" (?:people|employees) as of fiscal year end (20\d\d),", text, re.I):
            if year == fiscal:
                matches.append((period, n))
        for when, prior, n, previous in re.findall(r"\bas of " + stamp + r" and (20\d\d), our company had (?:approximately )?" +
                                                   count + r" and " + count + r" employees, respectively\b", text, re.I):
            if int(prior) == fiscal_end.year-1:
                matches.append((when, n))
    matches += [(d, n) for n, d in re.findall(
        r"(?:^|[.!?]\s+)" + workforce + worldwide + " as of " + stamp, text, re.I)]
    matches += [(d, n) for n, d in re.findall(
        r"the total number of [\w &.-]{1,50} employees, on a consolidated basis, was " +
        count + " as of " + stamp, text, re.I)]
    # Scaled headcounts need both an explicit global scope and a matching
    # dated figure. Do not extrapolate from a regional or divisional total.
    scaled = r"(?:approximately |about )?(\d{1,2}(?:\.\d{1,4})?) million (?:employees|people|associates)"
    global_counts = set(re.findall(r"\b(?:our |" + subject + r" (?:employed|had) )" + scaled +
                                   r" (?:worldwide|globally|around the world)\b", text, re.I))
    for value, when in re.findall(r"\b" + scaled + " as of " + stamp, text, re.I):
        if value in global_counts:
            matches.append((when, str(int(Decimal(value) * 1_000_000))))
    totals = {(int(n.replace(",", "")), datetime.strptime(d, "%B %d, %Y").date()) for d, n in matches}
    if len(totals) == 1:
        amount, day = totals.pop()
        filed = date.fromisoformat(rows["filingDate"][index])
        if kind == "annual" and day.isoformat() != rows["reportDate"][index]:
            return None
        if 0 < amount < 100_000_000 and day <= filed <= date.today() and (filed - day).days < 150:
            approximate = re.search(rf"\b(?:approximately|about|around|roughly) (?:{amount:,}|{amount}) (?:employees|people|workers|associates|team members|full[- ]time|with)\b", text, re.I)
            return amount, day.isoformat(), url, bool(approximate or combined) or any(
                Decimal(v) * 1_000_000 == amount for v in global_counts)


def _headcount(entity, deadline, issuer=None):
    claim = _latest_count(entity)
    # A dated secondary source must cover the latest verified annual filing year.
    annual = ""
    if issuer is None and (not claim or claim[1][:4] < str(date.today().year)):
        try:
            issuer = _issuer(entity, deadline)
        except (OSError, KeyError, TypeError, IndexError, ValueError):
            pass
    if issuer:
        rows = issuer["filings"]["recent"]
        annual = max((d[:4] for form, d in zip(rows["form"], rows["reportDate"])
                      if form in ("10-K", "20-F") and d), default="")
        if claim and claim[1][:4] < annual:
            claim = None
    source = "https://www.wikidata.org/wiki/" + entity["id"] + "#P1128"
    if issuer and (not claim or claim[1][:4] < str(date.today().year)):
        try:
            report = _earnings(entity, min(deadline - 3, time.monotonic() + 24), issuer)
            if report and (not claim or report[1] > claim[1]):
                return report
        except (OSError, KeyError, TypeError, IndexError, ValueError):
            pass
    title = entity.get("sitelinks", {}).get("enwiki", {}).get("title")
    if title and (not claim or int(claim[1][:4]) < date.today().year):
        try:
            result = _api(deadline, wikipedia=True, action="query", formatversion=2, titles=title,
                          prop="pageprops|revisions", ppprop="wikibase_item",
                          rvsection=0, rvprop="ids|content", rvslots="main")
            page, = result["query"]["pages"]
            if page.get("pageprops", {}).get("wikibase_item") == entity["id"]:
                revision = page["revisions"][0]
                alternate = _infobox(revision["slots"]["main"]["content"])
                if alternate and alternate[1] >= annual and (not claim or alternate[1] > claim[1][:4]):
                    return (*alternate, "https://en.wikipedia.org/w/index.php?oldid=" + str(revision["revid"]), None)
        except (OSError, KeyError, ValueError, IndexError):
            if not claim:
                raise OSError("Could not verify the company's linked Wikipedia record.")
    if not claim:
        raise ValueError("No verified dated employee total for this organization.")
    return (*claim, source, None)


def _listed_company(symbol, exchange, deadline):
    """Resolve an explicit exchange ticker or cashtag with two SEC records."""
    directory = "https://www.sec.gov/files/company_tickers_exchange.json"
    body = json.loads(_read(directory, deadline))
    if body.get("fields") != ["cik", "name", "ticker", "exchange"]:
        raise OSError("Unrecognized SEC listings format.")
    ciks = {str(cik).zfill(10) for cik, _, ticker, venue in body["data"]
            if ticker == symbol and venue and (not exchange or venue.upper() == exchange)}
    if len(ciks) != 1:
        raise ValueError("No unique SEC listing for this ticker and exchange.")
    cik = ciks.pop()
    if not re.fullmatch(r"[0-9]{10}", cik):
        raise ValueError("Missing SEC issuer identifier.")
    listing = f"https://data.sec.gov/submissions/CIK{cik}.json"
    issuer = json.loads(_read(listing, deadline))
    if str(issuer["cik"]).zfill(10) != cik or not any(
            ticker == symbol and venue and (not exchange or venue.upper() == exchange)
            for ticker, venue in zip(issuer["tickers"], issuer["exchanges"], strict=True)):
        raise ValueError("The filing record does not confirm this listing.")
    industry = issuer.get("sicDescription")
    if not industry or len(industry.encode()) > 256:
        raise ValueError("No verified industry for this listing.")
    report = _earnings(None, deadline, issuer)
    if not report:
        raise ValueError("No verified issuer-wide total in recent SEC filings.")
    count, when, source, approximate = report
    result = dict(company=issuer["name"], industry=industry, employee_count=count,
                  employee_count_as_of=when, source=source, listing_source=listing,
                  identity_source=directory, ticker=symbol)
    if approximate:
        result["employee_count_approximate"] = True
    return result


def solve(*, company):
    """Look up a company name, exact official domain or homepage."""
    if not isinstance(company, str) or not 1 <= len(company.strip()) <= 256:
        raise ValueError("Provide a company name or official domain.")
    query = company.strip()
    deadline = time.monotonic() + 38
    symbol = re.fullmatch(r"(?:(NASDAQ|NYSE)\s*:\s*|\$)([A-Z]{1,5})", query.upper())
    if symbol:
        return _listed_company(symbol[2], symbol[1], deadline)
    # Only look up the exact public host. Never fetch the visitor's URL or send its path.
    homepage = re.fullmatch(r"https?://([^/?#]+)(?:[/?#][^\s]*)?", query, re.I)
    if homepage and _DOMAIN.fullmatch(homepage[1].lower()):
        query = homepage[1]
    paired = re.fullmatch(r"(.+?)\s*\(https?://(" + _DOMAIN.pattern + r")(?:[/?#][^\s()]*)?\)", query, re.I)
    if paired:
        query = f"{paired[1]} ({paired[2]})"
    listing = re.fullmatch(r"(.+?)\s+\((?:(NASDAQ|NYSE):\s*)?([A-Z]{1,5})\)", query)
    if listing:
        query = listing[1]
    if re.search(r"[@:/?#\\\x00-\x1f]", query):
        raise ValueError("Use a company name or bare official domain.")
    qualified = re.fullmatch(r"(.+?)\s*\((" + _DOMAIN.pattern + r")\)", query, re.I)
    if qualified:
        query, domain = qualified[1], qualified[2].lower().removeprefix("www.")
    else:
        domain = query.lower().removeprefix("www.") if _DOMAIN.fullmatch(query.lower()) else None
    domain_only = domain and not qualified
    search = domain.split(".")[0] if domain_only else query
    if domain_only and search in ("global", "corporate", "group", "investors", "about"):
        search = domain.split(".")[1]
    hits = _api(deadline, action="wbsearchentities", language="en", search=search, limit=10)["search"]
    ids = [h["id"] for h in hits if domain_only or _brand(h.get("label", "")) == _brand(search)
           or _name(h.get("match", {}).get("text", "")) == _name(search)]
    # The public label can omit a legal suffix. Search the brand as a fallback,
    # then require an actual name or alias and a matching stock listing below.
    if not ids and listing and _brand(search) and _name(search) != _brand(search):
        hits = _api(deadline, action="wbsearchentities", language="en", search=_brand(search), limit=10)["search"]
        ids = [h["id"] for h in hits if _brand(h.get("label", "")) == _brand(search)]
    if not ids:
        raise ValueError("No exact company candidate found.")
    entities = _api(deadline, action="wbgetentities", ids="|".join(ids), languagefallback=1,
                    props="labels|aliases|claims|sitelinks", languages="en", sitefilter="enwiki")["entities"]
    matches = {}
    aliases = {h["id"]: h.get("match", {}).get("text", "") for h in hits}
    for key, entity in entities.items():
        name = entity.get("labels", {}).get("en", {}).get("value", "")
        legal = [v["text"] for v, _ in _claims(entity, "P1448") if v["language"] == "en"]
        names = [name, *legal, aliases[key]] + [v["value"] for v in entity.get("aliases", {}).get("en", [])]
        hosts = _domains(entity)
        # A software product can share a company's name, website and industry tags.
        if not name or not _related(entity, "P452"):
            continue
        if not (legal or _related(entity, "P159") or any(_claims(entity, "P1128"))):
            continue
        if domain and domain not in hosts:
            continue
        if listing and listing[3] not in _tickers(entity):
            continue
        suffix_match = (listing and listing[2] and _name(query).startswith(_brand(query) + " ")
                        and any(_brand(query) == _name(n) for n in names))
        if not domain_only and not suffix_match and not any(_name(query) in (_name(n), _brand(n)) for n in names):
            continue
        matches[entity["id"]] = (entity, name, legal, hosts)
    if domain_only and len(matches) > 1:
        # Acquired brands can point to the parent's homepage. Prefer an exact
        # company name on the verified domain, never an alias or a substring.
        matches = {k: row for k, row in matches.items()
                   if any(re.sub("[^a-z0-9]", "", _brand(n)) == search for n in [row[1], *row[2]])}
    if len(matches) != 1:
        raise ValueError("No unique company match. Provide its full legal name or official domain.")
    entity, name, legal, hosts = next(iter(matches.values()))
    issuer = None
    if listing and listing[2]:
        # A company may have transferred exchanges. Check the ticker together
        # with its present venue in the SEC record for the matched entity.
        issuer = _issuer(entity, deadline)
        if not issuer or not any(symbol == listing[3] and venue.upper() == listing[2]
                                 for symbol, venue in zip(issuer["tickers"], issuer["exchanges"], strict=True)
                                 if isinstance(venue, str)):
            raise ValueError("The issuer's filing record does not confirm this exchange and ticker.")
    if not domain and hosts:
        best = max(hosts.values())
        candidates = [h for h in hosts if hosts[h] == best]
        if len(candidates) > 1:
            brand = re.sub("[^a-z0-9]", "", _brand(name))
            candidates = [h for h in candidates if h.split(".")[0] == brand]
        if len(candidates) == 1:
            domain = candidates[0]
    sectors, places = _related(entity, "P452"), _related(entity, "P159")
    if len(sectors) > 50:
        raise ValueError("Industry could not be resolved.")
    # Labels and dated employment evidence are independent after identity resolution.
    with ThreadPoolExecutor(max_workers=1) as pool:
        employment = pool.submit(_headcount, entity, deadline, issuer)
        labels = _api(deadline, action="wbgetentities", ids="|".join((sectors + places)[:50]),
                      languagefallback=1, props="labels", languages="en")["entities"]
        count, when, source, approximate = employment.result()

    def describe(ids):
        terms = [labels.get(i, {}).get("labels", {}).get("en", {}).get("value") for i in ids]
        return ", ".join(t for t in terms if t and t != "International Standard Industrial Classification")

    industry = describe(sectors)
    if len(industry.encode()) > 256:
        industry = describe(sectors[:1])
    if not industry or len(industry.encode()) > 256:
        raise ValueError("Missing a supported industry label.")
    result = dict(company=legal[0] if len(legal) == 1 else name, employee_count=count,
                  industry=industry, employee_count_as_of=when, source=source,
                  identity_source="https://www.wikidata.org/wiki/" + entity["id"])
    if issuer:
        result["listing_source"] = f"https://data.sec.gov/submissions/CIK{str(issuer['cik']).zfill(10)}.json"
    if approximate:
        result["employee_count_approximate"] = True
    if domain:
        result["domain"] = domain
    if hq := describe(places):
        result["headquarters"] = hq
    return result
