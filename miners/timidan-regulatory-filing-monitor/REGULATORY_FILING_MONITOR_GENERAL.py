"""SEC EDGAR filing-date search using official submissions and history shards.

All forms associated with the issuer CIK count by default, including ownership
filings. An optional exact form after the issuer, e.g. "TSLA 10-Q", narrows it.
For periodic reports, an explicit fiscal year or period end selects report
dates. A plain calendar year selects EDGAR filing dates.
Source: https://www.sec.gov/search-filings/edgar-application-programming-interfaces
"""
import calendar
import gzip
import json
import re
import threading
import time
from datetime import date, datetime, timedelta
from functools import lru_cache
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

EXAMPLE = {"entity": "Tesla, Inc. 10-K", "period": "2025"}

# Explicit aliases from https://www.sec.gov/files/company_tickers.json (2026-12-19).
# Recheck the ticker in the CIK response before use. Keep these aliases ahead of the SEC directory.
_COMPANIES = {
    "AAPL": (320193, "Apple", "Apple Inc"),
    "MSFT": (789019, "Microsoft", "Microsoft Corp", "Microsoft Corporation"),
    "TSLA": (1318605, "Tesla", "Tesla Inc"),
    "NVDA": (1045810, "Nvidia", "Nvidia Corp", "Nvidia Corporation"),
    "GOOGL": (1652044, "Alphabet", "Alphabet Inc"),
    "AMZN": (1018724, "Amazon", "Amazon.com Inc"),
    "META": (1326801, "Meta Platforms", "Meta Platforms Inc"),
    "JPM": (19617, "JPMorgan Chase & Co", "JPMorgan Chase"),
    "AVGO": (1730168, "Broadcom", "Broadcom Inc"),
    "AMD": (2488, "Advanced Micro Devices", "Advanced Micro Devices Inc"),
    "V": (1403161, "Visa", "Visa Inc"),
    "WMT": (104169, "Walmart", "Walmart Inc"),
    "NFLX": (1065280, "Netflix", "Netflix Inc"),
    "ORCL": (1341439, "Oracle", "Oracle Corp"),
    "IBM": (51143, "International Business Machines Corp"),
    "ADBE": (796343, "Adobe", "Adobe Inc"),
    "INTC": (50863, "Intel", "Intel Corp"),
    "COST": (909832, "Costco", "Costco Wholesale", "Costco Wholesale Corporation"),
    "DIS": (1744489, "Disney", "The Walt Disney Company", "Walt Disney"),
    "COIN": (1679788, "Coinbase", "Coinbase Global"),
    "BRK-B": (1067983, "Berkshire Hathaway", "Berkshire Hathaway Inc"),
}
_TICKERS = "https://www.sec.gov/files/company_tickers.json"
_AGENT = "Telegraph-EDGAR-Filing-Monitor/1.1 (https://sanctions.eval.timidan.xyz)"
_LOCK = threading.Lock()
_last = 0.0


@lru_cache(maxsize=24)
def _read(filename, minute):
    """Bound request starts without serializing all network I/O."""
    global _last
    url = _TICKERS if filename == _TICKERS else "https://data.sec.gov/submissions/" + filename
    request = Request(url, headers={"User-Agent": _AGENT, "Accept-Encoding": "gzip"})
    for attempt in range(2):
        with _LOCK:
            time.sleep(max(0, _last + 0.25 - time.monotonic()))
            _last = time.monotonic()
        try:
            with urlopen(request, timeout=5) as response:
                stream = gzip.GzipFile(fileobj=response) if response.headers.get("Content-Encoding") == "gzip" else response
                return json.load(stream)
        except HTTPError as err:
            if attempt or err.code not in (502, 503, 504):
                raise
        except (TimeoutError, URLError, EOFError, ConnectionError):
            if attempt:
                raise
        time.sleep(0.4)


def _key(name):
    return " ".join(re.sub(r"[^\w]+", " ", name.upper().replace("&", " AND ")).split())


def _short(name):
    # The SEC directory can omit the leading article and abbreviate the legal
    # suffix. Preserve all other words and require a unique CIK in _issuer.
    name = re.sub(r"\s*/(?:[A-Z]{2}|NEW)/?$", "", name.upper())
    key = _key(name).removeprefix("THE ")
    return re.sub(r" (?:INC|INCORPORATED|CORP|CORPORATION|LLC|PLC|CO|COMPANY|LTD|LIMITED|SA|S A|NV|N V)$", "", key)


@lru_cache(maxsize=2)
def _directory(day):
    symbols, names = {}, {}
    for item in _read(_TICKERS, day).values():
        cik, ticker, title = int(item["cik_str"]), item["ticker"], item["title"]
        symbols.setdefault(ticker, set()).add(cik)
        for name in (_key(title), _short(title)):
            if name:
                names.setdefault(name, set()).add(cik)
    return symbols, names


def _issuer(name):
    match = re.fullmatch(r"(?:CIK[: #]*([0-9]{1,10})|([0-9]{10}))", name, re.I)
    if match and int(match[1] or match[2]):
        return int(match[1] or match[2]), None
    symbol = name.upper().removeprefix("$").replace(".", "-")
    key = _key(name)
    for ticker, (cik, *aliases) in _COMPANIES.items():
        if symbol == ticker or key in map(_key, aliases):
            return cik, ticker
    symbols, names = _directory(int(time.monotonic() // 86400))
    if symbol in symbols and len(symbols[symbol]) == 1:
        return next(iter(symbols[symbol])), symbol
    matches = names.get(key) or names.get(_short(name), set())
    if len(matches) != 1:
        raise ValueError("Supply a unique SEC-listed company, ticker, or CIK.")
    return next(iter(matches)), None


_FORM = re.compile(r"(?<![\w-])(?:(?:SEC(?: EDGAR)?|EDGAR) +)?(?:(?:forms?\s+)?((?:10[- ]?[KQ]|8[- ]?K|6[- ]?K|[24]0[- ]?F|"
                   r"13F-HR|S-[138]|F-[134]|144|(?:DEF|PRE|DEFA) ?14A|(?:SC |SCHEDULE )?13[DG]|"
                   r"424B[235]|NT 10-[KQ])(?:/A)?)s?(?![\w-])|form\s+([345](?:/A)?)s?\b)", re.I)
_PERIODIC = {"10-K", "20-F", "40-F", "10-Q"}
_SECTION16 = {"3", "4", "5", "3/A", "4/A", "5/A"}
_OWNERSHIP_LIST = re.compile(r"\bforms? ([345](?:/A)?(?:\s*(?:, *(?:and |or )?|/|and |or )"
                             r"[345](?:/A)?)+)\b", re.I)
_EXCLUDE = re.compile(r"\b(?:excluding|without|exclude) (?:section 16|insider ownership)"
                      r"(?: forms?| filings?| reports?)?\b", re.I)
_AMEND = re.compile(r"\b(?:including|include|with|and) (?:all )?amendments?\b", re.I)


def _query(entity, period):
    entity, period = (" ".join(s.split()) for s in (entity, period))
    forms = set()
    exclude_ownership = bool(_EXCLUDE.search(entity) or _EXCLUDE.search(period))
    include_amendments = bool(_AMEND.search(entity) or _AMEND.search(period))

    def take(match):
        form = (match[1] or match[2]).upper()
        # EDGAR spaces DEF 14A and PRE 14A, but additional material is DEFA14A.
        form = re.sub(r"^(DEF|PRE)14A", r"\1 14A", form).replace("DEFA 14A", "DEFA14A")
        if re.fullmatch(r"(?:SC |SCHEDULE )?13[DG](?:/A)?", form):
            # Old and structured EDGAR submission types coexist in issuer history.
            forms.update(prefix + form.split()[-1] for prefix in ("SC ", "SCHEDULE "))
        else:
            forms.add(re.sub(r"^(10|8|6|20|40)[ ]?([KQF])", r"\1-\2", form))
        return " "

    def clean(text):
        text = _EXCLUDE.sub(" ", _AMEND.sub(" ", text))
        text = _OWNERSHIP_LIST.sub(lambda m: ", ".join("Form " + f for f in
                                    re.findall(r"[345](?:/A)?", m[1], re.I)), text)
        text = re.sub(r"\bannual reports?\b", "10-K, 20-F, 40-F", text, flags=re.I)
        text = re.sub(r"\bquarterly reports?\b", "10-Q", text, flags=re.I)
        text = re.sub(r"\bcurrent reports?\b", "8-K", text, flags=re.I)
        if not re.fullmatch(r"CIK[: #]*[0-9]{1,10}", text.strip(), re.I):
            text = _FORM.sub(take, text)
        return text.strip(" ,:;–—-")

    name, period = clean(entity), clean(period)
    if not re.fullmatch(r"CIK[: #]*[0-9]{1,10}", name, re.I) and (m := re.search(r"\s+([345])$", name)):
        name = name[:m.start()]
        forms.add(m[1])
    if exclude_ownership and forms & _SECTION16:
        raise ValueError("Conflicting ownership filters.")
    if include_amendments:
        forms |= {f + "/A" for f in forms if not f.endswith("/A")}

    def trim(text):
        # Only drop separators and search wrappers at the edges, preserving dates and issuer IDs.
        edge = r"(?:\s|[,/;:–—-]|\band\b|\bor\b|\bonly\b|\(\s*\))+" if forms else r"\s+"
        text = re.sub(r"^" + edge + "|" + edge + "$", "", text, flags=re.I)
        text = re.sub(r"^(?:all +)?(?:(?:SEC +)?EDGAR +|SEC +)?filings? +(?:for +|by +)?", "", text, flags=re.I)
        text = re.sub(r" +(?:(?:SEC +)?EDGAR +|SEC +)?filings?$", "", text, flags=re.I)
        return re.sub(r"^" + edge + "|" + edge + "$", "", text, flags=re.I).strip(" ,:;–—-")

    name, period = trim(name), trim(period)
    name = re.sub(r"^(?:NASDAQ|NYSE|ticker)\s*:\s*", "", name, flags=re.I)
    if forms:
        name = re.sub(r" +(?:SEC(?: EDGAR)?|EDGAR)$", "", name, flags=re.I).strip(" ,:;–—-")
        period = re.sub(r"^(?:for|in|during) +", "", period, flags=re.I)
    return name, period, forms, exclude_ownership


def _resolve(name):
    # Cross-check both halves of a company (ticker) or company (CIK) request.
    m = re.fullmatch(r"(.+?)\s*\((?:NASDAQ:|NYSE:)?\s*([^()]+)\)", name, re.I)
    if not m:
        return _issuer(name)
    cik, ticker = _issuer(m[2].strip())
    if _issuer(m[1].strip())[0] != cik:
        raise ValueError("Issuer and ticker or CIK disagree.")
    return cik, ticker


def _shift_months(day, count):
    year, month = divmod(day.year * 12 + day.month - 1 + count, 12)
    return date(year, month+1, min(day.day, calendar.monthrange(year, month+1)[1]))


def _bound(text, right=False):
    """Explicit range endpoint. Expand calendar months and quarters at the selected edge."""
    if ordinal := re.search(r"\b([1-9]|[12]\d|3[01])(st|nd|rd|th)\b", text):
        day = int(ordinal[1])
        suffix = "th" if 11 <= day <= 13 else {1:"st", 2:"nd", 3:"rd"}.get(day % 10, "th")
        if ordinal[2] != suffix:
            raise ValueError("Incorrect calendar ordinal.")
        text = text[:ordinal.start(2)] + text[ordinal.end():]
    if m := re.fullmatch(r"q([1-4]) (\d{4})", text):
        start = date(int(m[2]), int(m[1])*3-2, 1)
        return _shift_months(start, 3) - timedelta(days=1) if right else start
    for fmt in ("%Y-%m-%d", "%b %d %Y", "%B %d %Y", "%d %b %Y", "%d %B %Y",
                "%Y-%m", "%b %Y", "%B %Y", "%Y"):
        try:
            start = datetime.strptime(text, fmt).date()
        except ValueError:
            continue
        if right and "%d" not in fmt:
            return _shift_months(start, 12 if fmt == "%Y" else 1) - timedelta(days=1)
        return start
    raise ValueError("Supply a clear calendar date or period.")


def _window(period, today=None):
    today = today or datetime.now(ZoneInfo("America/New_York")).date()
    text = " ".join(period.lower().replace("_", " ").replace("–", " - ").replace("—", " - ").replace(",", "").split())
    # Keep explicit filing dates separate from the report-period branch in solve.
    text = re.sub(r"^filed (?:on )?", "", text)
    text = re.sub(r"^(?:the |during |in |for )+", "", text)
    text = re.sub(r"^between (.+) and (.+)$", r"\1 to \2", text)
    text = re.sub(r"^(first|second|third|fourth) (quarter|half) (?:of )?", lambda m:
                  m[2][0] + str(("first","second","third","fourth").index(m[1])+1) + " ", text)
    text = re.sub(r"^(?:previous|prior) ", "last ", text)
    text = re.sub(r"^(?:last|past) (one|three|six|twelve) ", lambda m: "last " + {"one":"1", "three":"3", "six":"6", "twelve":"12"}[m[1]] + " ", text)
    text = re.sub(r"^(?:past|trailing) (day|week|month|year)$", r"last 1 \1", text)
    text = re.sub(r"^(?:from )?(\d{4}-\d\d-\d\d) (?:to|through|-) (?:present|today|now)$", r"since \1", text)
    end = today
    if text in ("today", "yesterday"):
        start = end = today - timedelta(days=int(text == "yesterday"))
    elif text in ("ytd", "year to date", "year-to-date", "this year", "current year", "this calendar year"):
        start = today.replace(month=1, day=1)
    elif text in ("last week", "this week"):
        start = today - timedelta(days=today.weekday())
        if text == "last week":
            end, start = start - timedelta(days=1), start - timedelta(days=7)
    elif text in ("mtd", "qtd", "this month", "this quarter", "current quarter", "current month",
                  "last month", "last quarter", "last year"):
        size = 12 if "year" in text else 3 if "quarter" in text or text == "qtd" else 1
        start = today.replace(month=((today.month-1)//size)*size+1, day=1)
        if text.startswith("last "):
            end, start = start - timedelta(days=1), _shift_months(start, -size)
    elif m := re.fullmatch(r"(?:calendar year |year |cy ?)?(\d{4})", text):
        start = date(int(m[1]), 1, 1)
        end = min(date(start.year, 12, 31), today)
    elif m := re.fullmatch(r"since (.+)", text):
        start = _bound(m[1])
    elif m := re.fullmatch(r"(?:from )?(.+?)(?: (?:to|through|until|-) |/|\.\.|"
                           r"(?<=\d{4}-\d\d-\d\d)(?:to|through|until|-)|(?:(?<=[a-z])|(?<=q[1-4]))-(?=[a-z]))(.+)", text):
        left, right = m[1].strip(), m[2].strip()
        if not re.search(r"\d{4}", left) and re.search(r" \d{4}$", right):
            left += right[-5:]
        start, end = _bound(left), _bound(right, True)
    elif m := re.fullmatch(r"(?:h([12])[ -]?(\d{4})|(\d{4})[ -]?h([12]))", text):
        year, half = int(m[2] or m[3]), int(m[1] or m[4])
        start = date(year, 6 * half - 5, 1)
        end = min(_shift_months(start, 6) - timedelta(days=1), today)
    elif m := re.fullmatch(r"(?:q([1-4])[ -]?(\d{4})|(\d{4})[ -]?q([1-4]))", text):
        year, quarter = int(m[2] or m[3]), int(m[1] or m[4])
        start = date(year, 3 * quarter - 2, 1)
        end = min(_shift_months(start, 3) - timedelta(days=1), today)
    elif m := re.fullmatch(r"(?:last|past|trailing|rolling) ([1-9][0-9]{0,3}) (days?|weeks?|months?|years?)", text):
        n, unit = int(m[1]), m[2].rstrip("s")
        if unit in ("day", "week"):
            start = today - timedelta(days=n * (7 if unit == "week" else 1) - 1)
        else:
            start = _shift_months(today, -n * (12 if unit == "year" else 1)) + timedelta(days=1)
    else:
        start = _bound(text)
        end = min(_bound(text, True), today)
    if not date(1994, 1, 1) <= start <= end <= today:
        raise ValueError("Use an ordered EDGAR period from 1994 through today.")
    return start, end


def _rows(table):
    dates, accessions, forms = (table[k] for k in ("filingDate", "accessionNumber", "form"))
    if any(not isinstance(values, list) for values in (dates, accessions, forms)):
        raise ValueError("Invalid SEC filing columns.")
    # Optional annotations must never change whether an accession is counted.
    def optional(key, i):
        values = table.get(key)
        v = values[i] if isinstance(values, list) and len(values) == len(dates) else None
        return v.strip() if isinstance(v, str) else ""
    rows = []
    for i, (day, number, kind) in enumerate(zip(dates, accessions, forms, strict=True)):
        if not (re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", number)
                and isinstance(kind, str) and kind.strip()):
            raise ValueError("Incomplete SEC filing metadata.")
        rows.append((date.fromisoformat(day), optional("acceptanceDateTime", i), number,
                     kind.strip(), optional("primaryDocDescription", i), optional("reportDate", i)))
    return rows


def solve(entity=None, period=None, **extra):
    if extra or not all(isinstance(s, str) and s.strip() and len(s.encode()) <= 256 for s in (entity, period)):
        raise ValueError("Supply one SEC issuer and one period.")
    market = re.search(r"(?:^|\()(NASDAQ|NYSE)\s*:\s*", entity.strip(), re.I)
    name, period, forms, exclude_ownership = _query(entity.strip(), period.strip())
    latest = period.lower() in ("latest", "most recent", "latest filing", "most recent filing")
    today = datetime.now(ZoneInfo("America/New_York")).date()
    quarter = re.fullmatch(r"(?:Q([1-3]) (FY ?\d{4})|(FY ?\d{4}) Q([1-3]))", period, re.I)
    if quarter:
        if not forms or not forms <= {"10-Q", "10-Q/A"}:
            raise ValueError("Supply the quarterly report form for a fiscal quarter.")
        period = quarter[2] or quarter[3]
    fiscal = re.fullmatch(r"(?:FY|fiscal year) ?(\d{4})", period, re.I)
    report = re.fullmatch(r"(?:report(?:ing)? period|quarter|year) (?:ended|ending) (.+)", period, re.I)
    periodic = bool(forms) and all(form.removesuffix("/A") in _PERIODIC for form in forms)
    if fiscal:
        year = int(fiscal[1])
        if not 1995 <= year <= today.year:
            raise ValueError("Use a completed fiscal year.")
        # The actual annual report date can differ from the nominal fiscal year end.
        start, end = date(year-1, 1, 1), today if periodic else min(today, date(year+1, 12, 31))
    elif report:
        if not periodic:
            raise ValueError("Select an annual or quarterly form for a report date.")
        stated = report[1].lower().replace(",", "")
        start = _bound(stated)
        if not date(1994, 1, 1) <= start <= today or start != _bound(stated, True):
            raise ValueError("Specify a single report date.")
        end = today
    else:
        start, end = (date(1994, 1, 1), today) if latest else _window(period, today)
    cik, ticker = _resolve(name)
    stem = f"CIK{cik:010d}"
    minute = int(time.monotonic() // 60)
    try:
        doc = _read(stem + ".json", minute)
    except HTTPError as err:
        if err.code == 404:
            raise ValueError("SEC issuer not found.") from err
        raise
    def matches(row):
        if exclude_ownership and row[3] in _SECTION16:
            return False
        return start <= row[0] <= end and (fiscal or not forms or row[3] in forms)
    try:
        if (str(doc["cik"]).zfill(10) != stem[3:] or not isinstance(doc["name"], str)
                or not doc["name"].strip() or not isinstance(doc["tickers"], list)
                or (ticker and ticker not in doc["tickers"])):
            raise ValueError("SEC identity mismatch.")
        if market and (ticker, market[1].upper()) not in {
                (t, x.upper()) for t,x in zip(doc["tickers"], doc["exchanges"], strict=True) if x}:
            raise ValueError("Ticker and reported exchange disagree.")
        filings = doc["filings"]
        rows = _rows(filings["recent"])
        if not rows or not isinstance(filings["files"], list):
            raise ValueError("Incomplete SEC submission history.")
        rows = list(filter(matches, rows))
        for part in sorted(filings["files"], key=lambda d: d["filingTo"], reverse=True):
            lo, hi = date.fromisoformat(part["filingFrom"]), date.fromisoformat(part["filingTo"])
            if lo > hi or not re.fullmatch(stem + r"-submissions-[0-9]+\.json", part["name"]):
                raise ValueError("Invalid SEC archive metadata.")
            if latest and rows and hi < max(rows)[0]:
                break
            if lo <= end and hi >= start:
                history = _rows(_read(part["name"], minute))
                if (not history or len(history) != part["filingCount"]
                        or min(history)[0] != lo or max(history)[0] != hi):
                    raise ValueError("Incomplete SEC archive.")
                rows.extend(filter(matches, history))
    except (KeyError, TypeError, ValueError) as err:
        raise ValueError("Could not verify complete SEC filing history for that issuer.") from err

    if fiscal or report:
        # A named periodic report can be filed after the accounting window closes.
        # Ordinary filing queries continue to use the date EDGAR assigned to the filing.
        if report:
            lower, upper = start - timedelta(days=1), start
        else:
            ends = {date.fromisoformat(r[5]) for r in rows if r[3] in {"10-K", "20-F", "40-F"} and r[5]}
            previous, current = ([d for d in ends if d.year == n] for n in (year-1, year))
            if len(previous) != 1 or len(current) != 1 or not 350 <= (current[0]-previous[0]).days <= 380:
                raise ValueError("Two consecutive annual report dates are needed for a fiscal window.")
            lower, upper = previous[0], current[0]
            if quarter:
                ends = sorted({date.fromisoformat(r[5]) for r in rows if r[3] == "10-Q" and r[5]
                               and lower < date.fromisoformat(r[5]) < upper})
                # Annual closings may follow a longer fourth quarter. Use
                # actual 10-Q report dates, never an assumed quarter length.
                if len(ends) != 3:
                    raise ValueError("Need three distinct quarterly report dates between annual reports.")
                upper = ends[int(quarter[1] or quarter[4]) - 1]
                lower = upper - timedelta(days=1)
        if forms:
            rows = [r for r in rows if r[3] in forms]
        rows = [r for r in rows if lower < (date.fromisoformat(r[5]) if periodic else r[0]) <= upper]
    titles, urls, seen = [], [], set()
    for day, accepted, number, kind, title, report in sorted(rows, reverse=True):
        if number in seen:
            raise ValueError("Duplicate SEC accession in the selected period.")
        seen.add(number)
        label = f"{day} | Form {kind}"
        if title and title.upper() not in (kind, "FORM " + kind):
            label += f" | {title}"
        if report:
            label += f" | report {report}"
        if accepted:
            label += f" | accepted {accepted}"
        titles.append(f"{label} | {number}")
        urls.append(f"https://www.sec.gov/Archives/edgar/data/{cik}/{number.replace('-', '')}/{number}-index.htm")
        if latest:
            break
    return {"entity": doc["name"], "filing_count": len(titles), "filings": titles, "urls": urls}
