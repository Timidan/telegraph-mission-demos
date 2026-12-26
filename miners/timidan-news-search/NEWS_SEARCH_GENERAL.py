"""Find recent UK government press releases matching an English topic."""
import json
import re
from datetime import datetime, timedelta, timezone
from http.client import HTTPSConnection, HTTPException
from urllib.parse import urlencode

_HOST = "www.gov.uk"
_STOP = set("a an and are as at by for from in is it of on or the to about with news "
            "latest recent headlines please find show me any uk government releases press".split())


def _words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOP}


def _fetch(query):
    params = {"q": query, "filter_content_store_document_type": "press_release",
              "order": "-public_timestamp", "count": 100,
              "fields": "title,link,description,public_timestamp,content_store_document_type"}
    conn = HTTPSConnection(_HOST, timeout=5)
    try:
        conn.request("GET", "/api/search.json?" + urlencode(params),
                     headers={"Accept": "application/json", "User-Agent": "TelegraphUKNews/1.0"})
        response = conn.getresponse()
        if response.status != 200:
            raise OSError("GOV.UK search unavailable")
        raw = response.read(1048577)
        if len(raw) > 1048576:
            raise OSError("Oversized response from GOV.UK")
        rows = json.loads(raw)["results"]
        if not isinstance(rows, list):
            raise OSError("Unexpected GOV.UK search response")
        return rows
    except (ValueError, KeyError, TypeError, HTTPException) as exc:
        raise OSError("Invalid GOV.UK search response") from exc
    finally:
        conn.close()


def solve(query):
    topic = " ".join(query.split())
    terms = _words(topic)
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 .,'’&()\-]{1,95}", topic)
            or not terms or len(terms) > 8 or not any(len(term) >= 2 for term in terms)):
        raise ValueError("Use a short public topic or organisation name for UK government news.")
    now = datetime.now(timezone.utc)
    candidates = []
    # Remove framing words while keeping the order of meaningful terms.
    search = " ".join(w for w in re.findall(r"[A-Za-z0-9]+", topic) if w.lower() in terms)
    for row in _fetch(search):
        if not isinstance(row, dict) or row.get("content_store_document_type") != "press_release":
            continue
        title, summary, path, stamp = (row.get(k) for k in ("title", "description", "link", "public_timestamp"))
        if not all(isinstance(x, str) for x in (title, summary, path, stamp)):
            continue
        if not re.fullmatch(r"/government/news/[\w-]+", path):
            continue
        try:
            moment = datetime.fromisoformat(stamp)
        except ValueError:
            continue
        if moment.tzinfo is None or not now - timedelta(days=30) <= moment <= now:
            continue
        title = " ".join(title.split())
        words = _words(title)
        summary = " ".join(summary.split())
        if not title or not terms <= (words | _words(summary)):
            continue
        # Include the official summary when the headline cannot explain the match.
        detail = "" if terms <= words else summary
        candidates.append((moment.astimezone(timezone.utc), title, f"https://{_HOST}{path}", detail))

    used, sources, reports = set(), [], []
    for moment, title, url, detail in sorted(candidates, reverse=True):
        key = re.sub(r"\W+", " ", title.lower()).strip()
        if url in sources or key in used:
            continue
        used.add(key)
        sources.append(url)
        reports.append(f"{moment.date()} — {title}" + (f" | {detail}" if detail else ""))
        if len(reports) == 3:
            break
    if not reports:
        raise ValueError("No recent UK press release matched the topic in its title and summary.")
    lead = reports[0].split(" — ", 1)[1].rstrip(".")
    if " | " not in lead and len(lead) <= 79 and not re.search(r"[?!]|\.\s", lead):
        brief = lead + "."
    else:
        brief = f"A UK government release on {reports[0][:10]} covers {search}."
        if len(brief) > 80:
            brief = f"The latest matching UK press release is dated {reports[0][:10]}."
    return {"brief": brief, "sources": sources, "result_count": len(sources),
            "answer": "UK government press releases, newest first (UTC)\n" + "\n".join(reports)}
