"""Rank Europe PMC's PubMed journal results by title coverage, then index relevance."""

import gzip
import json
import re
from datetime import date, datetime, timezone
from html import unescape
from http.client import HTTPSConnection, HTTPException
from urllib.parse import urlencode


EXAMPLE = {"query": "Find 3 papers on hospital appointment reminders published since 2021"}
HOST = "www.ebi.ac.uk"
WORDS = "one two three four five six seven eight nine ten".split()
NUMBER = r"(?:\d+|" + "|".join(WORDS) + ")"
RCT = r"(?:randomi[sz]ed (?:controlled |clinical )?trials?|rcts?)"
META = r"meta[ -]analys[ie]s"
STOP = set("""a an about academic and are articles article by can do does find for from
    give how i in is journal journals list literature me of on papers paper please published
    research scholarly search show studies study the to top what which with you""".split())


def _number(text):
    return WORDS.index(text) + 1 if text in WORDS else int(text)


def _search_terms(query, today):
    if not isinstance(query, str) or len(query.encode()) > 256:
        raise ValueError("Supply a literature search of at most 256 bytes.")
    text = " ".join(query.lower().split())
    study = rf"(?:papers?|articles?|studies|systematic reviews?|{META}|{RCT})"
    text = re.sub(rf"\brecent (?={study}\b)", "", text)
    count = re.search(
        rf"\b({NUMBER}) (?=(?:peer[ -]reviewed |academic |research |journal |open[ -]access )*"
        rf"{study}\b)", text
    )
    limit = _number(count[1]) if count else 5
    if not 1 <= limit <= 10:
        raise ValueError("Request one to ten citations.")
    if count:
        text = text[:count.start()] + text[count.end():]

    start, end = date(1800, 1, 1), today
    interval = re.search(r"\b(?:between |from )?(\d{4})(?: (?:and|to|through) |\s*[-–]\s*)(\d{4})\b", text)
    recent = re.search(rf"\b(?:in )?(?:the )?(?:last|past) ({NUMBER}) years?\b", text)
    single = re.search(r"\b(since|from|after|before|in) (\d{4})\b", text)
    if interval:
        start = date(int(interval[1]), 1, 1)
        end = min(today, date(int(interval[2]), 12, 31))
    elif recent:
        years = _number(recent[1])
        if not 1 <= years <= 200:
            raise ValueError("Specify between 1 and 200 years.")
        try:
            start = today.replace(year=today.year - years)
        except ValueError:  # February 29 in a non-leap target year
            start = date(today.year - years, 2, 28)
    elif single:
        year = int(single[2])
        if single[1] != "before":
            start = date(year + (single[1] == "after"), 1, 1)
        if single[1] in ("before", "in"):
            end = min(today, date(year - (single[1] == "before"), 12, 31))
    window = interval or recent or single
    if window:
        text = text[:window.start()] + " " + text[window.end():]
    if start > end:
        raise ValueError("Specify a valid publication period ending by today.")

    filters = ["SRC:MED", "HAS_DOI:Y", 'PUB_TYPE:"Journal Article"', f"FIRST_PDATE:[{start} TO {end}]"]
    scope = [f"{start} to {end}"]
    # A review of trials is itself indexed as a review. Require trial evidence
    # in the title/abstract instead of demanding two incompatible article types.
    nested = rf"\b(systematic reviews?|{META}) (?:of|including|based on) {RCT}\b"
    if re.search(nested, text):
        filters.append('(TITLE_ABS:"randomized controlled trials" OR '
                       'TITLE_ABS:"randomised controlled trials" OR TITLE_ABS:"RCTs")')
        text = re.sub(nested, r"\1", text)
    for pattern, condition, label in (
        (r"\bsystematic reviews?\b", 'PUB_TYPE:"Systematic Review"', "systematic review"),
        (rf"\b{META}\b", 'PUB_TYPE:"Meta-Analysis"', "meta-analysis"),
        (rf"\b{RCT}\b", 'PUB_TYPE:"Randomized Controlled Trial"', "randomized controlled trial"),
        (r"\bopen[ -]access\b", "OPEN_ACCESS:Y", "open access"),
    ):
        if re.search(pattern, text):
            filters.append(condition)
            scope.append(label)
            text = re.sub(pattern, " ", text)
    text = re.sub(r"\bpeer[ -]reviewed\b", " ", text)
    # Keep disease subtype numbers bound to their diagnoses, distinct from result counts.
    words = re.findall(r"\btype [12] diabetes\b|[^\W_]+(?:-[^\W_]+)*", text)
    terms = list(dict.fromkeys(word for word in words if word not in STOP))
    if not any(any(c.isalpha() for c in word) for word in terms):
        raise ValueError("Specify a topic for the literature search.")
    filters.extend(f'TITLE_ABS:"{word}"' for word in terms)
    expression = " AND ".join(filters) + ' NOT PUB_TYPE:"Retracted Publication"'
    return expression, limit, terms, scope


def _fetch(path):
    conn = HTTPSConnection(HOST, timeout=10)
    try:
        conn.request("GET", path, headers={"Accept": "application/json", "Accept-Encoding": "gzip"})
        response = conn.getresponse()
        if response.status != 200:
            raise OSError("Europe PMC search unavailable.")
        body = gzip.GzipFile(fileobj=response) if response.getheader("Content-Encoding") == "gzip" else response
        data = json.loads(body.read(512_000))
        return data["hitCount"], data["resultList"]["result"]
    except (ValueError, HTTPException, EOFError, KeyError, TypeError) as exc:
        raise OSError("Incomplete Europe PMC response.") from exc
    finally:
        conn.close()


def solve(*, query):
    today = datetime.now(timezone.utc).date()
    expression, limit, terms, scope = _search_terms(query, today)
    topic = " ".join(terms)
    path = "/europepmc/webservices/rest/search?" + urlencode(
        {"query": expression, "format": "json", "resultType": "lite", "pageSize": 30}
    )
    total, records = _fetch(path)
    if type(total) is not int or not 0 <= total <= 100_000_000 or not isinstance(records, list):
        raise OSError("Invalid Europe PMC result count.")
    if len(records) > total or any(not isinstance(r, dict) for r in records):
        raise OSError("Invalid Europe PMC results.")

    required_types = [kind for kind in scope[1:] if kind != "open access"]
    trials = "randomized controlled trial" in required_types

    def coverage(row):
        title = (row.get("title") or "").lower()
        matches = sum(bool(re.search(r"\b" + re.escape(term) + r"\b", title)) for term in terms)
        secondary = trials and bool(re.search(r"\b(?:secondary|post[ -]hoc|subgroup|pooled) analys", title))
        return matches, not secondary

    titles, dois, citations = [], [], []
    for row in sorted(records, key=coverage, reverse=True):
        doi = (row.get("doi") or "").strip().lower()
        title = unescape(re.sub(r"<[^>]+>", "", row.get("title") or "")).strip()
        published = row.get("firstPublicationDate") or row.get("pubYear")
        if not (title and published and row.get("pmid") and re.fullmatch(r"10\.\d{4,9}/\S+", doi)):
            continue
        types = {t.strip() for t in (row.get("pubType") or "").lower().split(";")}
        if doi in dois or "retracted publication" in types or not all(t in types for t in required_types):
            continue
        titles.append(title)
        dois.append(doi)
        citations.append(f"{len(titles)}. {title} ({row.get('journalTitle', 'PubMed')}, {published}). "
                         f"PMID {row['pmid']} · https://doi.org/{doi}")
        if len(titles) == limit:
            break
    if total and not titles:
        raise OSError("Europe PMC returned no complete citations.")
    noun = "article" if total == 1 else "articles"
    kind = required_types[0] if required_types else "article"
    if trials:
        kind = "RCT paper"  # a secondary analysis may share its parent trial's index term
    if total != 1:
        kind = "meta-analyses" if kind == "meta-analysis" else kind + "s"
    brief = f"Europe PMC found {total:,} {kind} on {topic}."
    if len(brief) > 80:
        brief = f"Europe PMC found {total:,} matching {kind} with DOIs."
    summary = f"Europe PMC found {total:,} PubMed journal {noun} with DOIs for “{topic}” ({', '.join(scope)})."
    if titles:
        summary += f" Showing {len(titles)} ranked by title matches, then index relevance."
        if trials:
            summary += " Ties favor titles without an explicit secondary analysis label. Counts refer to papers."
    if 'TITLE_ABS:"RCTs"' in expression:
        summary += " Trial mentions are matched in titles and abstracts. Inclusion criteria are unchecked."
    if re.search(r"peer[ -]reviewed", query, re.I):
        summary += " Journal indexing alone does not verify peer review."
    return {"answer": "\n".join([summary, *citations]), "paper_titles": titles, "dois": dois,
            "total_matches": total, "brief": brief, "source": f"https://{HOST}{path}",
            "as_of": today.isoformat()}
