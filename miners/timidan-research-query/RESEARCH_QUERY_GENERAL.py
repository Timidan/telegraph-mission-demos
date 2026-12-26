"""Answer one exoplanet parameter question from a cited NASA Planetary Systems record."""
import json
import math
import re
from html import unescape
from http.client import HTTPSConnection, HTTPException
from urllib.parse import urlencode

HOST = "exoplanetarchive.ipac.caltech.edu"
EXAMPLE = {"question": "How long does TRAPPIST-1 e take to orbit its star? Cite your source."}
# Each parameter is taken from one default PS row. Do not combine different fits.
FIELDS = {
    "orbital period": ("pl_orbper", "days"),
    "radius": ("pl_rade", "Earth radii"),
    "eccentricity": ("pl_orbeccen", ""),
    "semi-major axis": ("pl_orbsmax", "au"),
    "equilibrium temperature": ("pl_eqt", "K"),
}
METRIC = r"(orbital period|radius|(?:orbital )?eccentricity|semi[- ]?major axis|equilibrium temperature)"
NAME = r"([a-z0-9][a-z0-9+(). -]{0,40}(?: |(?<=\d))[b-z])"


def _parse(question):
    if not isinstance(question, str) or not 1 <= len(question.encode()) <= 256:
        raise ValueError("Supply one public research question up to 256 bytes.")
    q = " ".join(question.casefold().replace("’", "'").split()).rstrip("?. ")
    q = re.sub(r"[?., ]+(?:please )?(?:cite (?:your |the |a )?sources?|with (?:a )?(?:citation|source)s?)$", "", q)
    q = re.sub(r"^(?:(?:please )?(?:what is|what's|give me|report|find) (?:the )?)(?:reported )?", "", q)
    q = re.sub(r"^(radius) in earth radii (of|for) ", r"\1 \2 ", q)
    units = re.search(r" in (days|earth radii|au|kelvin|k)$", q)
    if units:
        q = q[:units.start()]
    if match := re.fullmatch(METRIC + r" (?:of|for) (?:the )?(?:exoplanet )?" + NAME, q):
        metric, planet = match.groups()
    elif match := re.fullmatch(NAME + r"'s " + METRIC, q):
        planet, metric = match.groups()
    elif match := re.fullmatch(r"how (?:long|many (?:earth )?days) does (?:it take (?:for )?)?" + NAME +
                               r" (?:take )?to (?:orbit|circle) its (?:host )?star", q):
        planet, metric = match[1], "orbital period"
    else:
        raise ValueError("Ask about the orbital period, radius, eccentricity, semi-major axis or equilibrium temperature of one named exoplanet.")
    if re.search(r"\b(?:and|or|vs|compare|than|in|of|for|only|from|excluding|assuming|is|with)\b", planet):
        raise ValueError("Use a single exact planet designation.")
    planet = re.sub(r"(?<=\d)([b-z])$", r" \1", planet)
    metric = re.sub("semi[- ]?major", "semi-major", metric).replace("orbital eccentricity", "eccentricity")
    col, unit = FIELDS[metric]
    if units and units[1].replace("kelvin", "k") != unit.lower():
        raise ValueError("That unit does not match the requested archive parameter.")
    return metric, planet, col, unit


def _read(path):
    conn = HTTPSConnection(HOST, timeout=12)
    try:
        conn.request("GET", path, headers={"User-Agent": "TelegraphResearch/1.0"})
        response = conn.getresponse()
        if response.status != 200 or not response.getheader("Content-Type", "").startswith("application/json"):
            raise OSError("NASA archive unavailable.")
        raw = response.read(32001)
        if len(raw) > 32000:
            raise OSError("Unexpected archive response size.")
        rows = json.loads(raw)
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise OSError("Unexpected archive record.")
        return rows
    except (HTTPException, ValueError) as exc:
        raise OSError("Could not read the archive record.") from exc
    finally:
        conn.close()


def _number(x):
    return type(x) in (float, int) and math.isfinite(x)


def solve(question):
    metric, name, col, unit = _parse(question)
    query = (f"select pl_name,{col},{col}err1,{col}err2,{col}lim,pl_refname "
             f"from ps where default_flag=1 and lower(pl_name)='{name}'")
    path = "/TAP/sync?" + urlencode({"query": query, "format": "json"})
    rows = _read(path)
    if len(rows) != 1 or str(rows[0].get("pl_name")).casefold() != name:
        raise ValueError("No unique default solution for this exact planet.")
    row = rows[0]
    value, upper, lower, limit = (row.get(col + s) for s in ("", "err1", "err2", "lim"))
    if (type(limit) is not int or limit != 0 or not _number(value) or
            not (0 <= value < 1 if metric == "eccentricity" else value > 0)):
        raise ValueError("No point value for this parameter in the default solution.")
    planet = row["pl_name"]
    ref = " ".join(unescape(re.sub(r"<[^>]*>", "", row.get("pl_refname") or "")).split())
    quantity = str(int(value)) if value == int(value) else str(value)
    if unit:
        quantity += " " + unit
    brief = f"{planet} has a reported {metric} of {quantity}."
    if len(brief) > 80:
        brief = f"The reported {metric} is {quantity}."
    if len(brief) > 80:
        raise ValueError("This value cannot be expressed within the brief limit.")
    answer = (f"The default Planetary Systems solution in the NASA Exoplanet Archive [1] "
              f"gives {planet} a value of {quantity} for its {metric}.")
    if ref:
        answer += f" The archive credits {ref}."
    if _number(upper) and _number(lower) and lower < 0 < upper:
        answer += f" The reported upper and lower errors are +{upper:g} and {lower:g}" + (f" {unit}." if unit else ".")
    else:
        answer += " This record supplies no two-sided uncertainty for that value."
    return dict(answer=answer, source_count=1, sources=["https://" + HOST + path], brief=brief)

