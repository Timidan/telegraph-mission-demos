"""Verify a single dated country-statistic claim against World Development Indicators."""
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache
from http.client import HTTPSConnection, HTTPException
import json
import re
import time

# Country and territory IDs from /v2/country on 2026-12-26, excluding regional
# aggregates. Values are always looked up, never embedded.
_ECONOMIES = frozenset("""
ABW AFG AGO ALB AND ARE ARG ARM ASM ATG AUS AUT AZE BDI BEL BEN BFA BGD BGR BHR
BHS BIH BLR BLZ BMU BOL BRA BRB BRN BTN BWA CAF CAN CHE CHI CHL CHN CIV CMR COD
COG COL COM CPV CRI CUB CUW CYM CYP CZE DEU DJI DMA DNK DOM DZA ECU EGY ERI ESP
EST ETH FIN FJI FRA FRO FSM GAB GBR GEO GHA GIB GIN GMB GNB GNQ GRC GRD GRL GTM
GUM GUY HKG HND HRV HTI HUN IDN IMN IND IRL IRN IRQ ISL ISR ITA JAM JOR JPN KAZ
KEN KGZ KHM KIR KNA KOR KWT LAO LBN LBR LBY LCA LIE LKA LSO LTU LUX LVA MAC MAF
MAR MCO MDA MDG MDV MEX MHL MKD MLI MLT MMR MNE MNG MNP MOZ MRT MUS MWI MYS NAM
NCL NER NGA NIC NLD NOR NPL NRU NZL OMN PAK PAN PER PHL PLW PNG POL PRI PRK PRT
PRY PSE PYF QAT ROU RUS RWA SAU SDN SEN SGP SLB SLE SLV SMR SOM SRB SSD STP SUR
SVK SVN SWE SWZ SXM SYC SYR TCA TCD TGO THA TJK TKM TLS TON TTO TUN TUR TUV TZA
UGA UKR URY USA UZB VCT VEN VGB VIR VNM VUT WSM XKX YEM ZAF ZMB ZWE
""".split())
_ALIAS = {
    "us": "usa", "u.s.": "usa", "u.s.a.": "usa", "united states of america": "usa",
    "uk": "gbr", "u.k.": "gbr", "south korea": "kor", "north korea": "prk",
    "turkey": "tur", "egypt": "egy", "iran": "irn", "russia": "rus", "vietnam": "vnm",
    "republic of the congo": "cog", "democratic republic of the congo": "cod",
}
_METRICS = {
    "population": ("SP.POP.TOTL", "people"),
    "total population": ("SP.POP.TOTL", "people"),
    "life expectancy": ("SP.DYN.LE00.IN", "years"),
    "life expectancy at birth": ("SP.DYN.LE00.IN", "years"),
    "access to electricity": ("EG.ELC.ACCS.ZS", "%"),
    "electricity access": ("EG.ELC.ACCS.ZS", "%"),
    "urban population share": ("SP.URB.TOTL.IN.ZS", "%"),
    "internet usage": ("IT.NET.USER.ZS", "%"),
    "share of people using the internet": ("IT.NET.USER.ZS", "%"),
}
_RELATIONS = {
    ">": ">", "over": ">", "above": ">", "exceeded": ">", "more than": ">", "greater than": ">",
    "<": "<", "under": "<", "below": "<", "less than": "<", "fewer than": "<",
    ">=": ">=", "at least": ">=", "<=": "<=", "at most": "<=", "no more than": "<=",
    "=": "=", "exactly": "=", "approximately": "~", "about": "~", "around": "~",
}
_METRIC = "|".join(sorted(_METRICS, key=len, reverse=True))
_RELATION = "|".join(sorted(_RELATIONS, key=len, reverse=True))
_NUMBER = r"(?:[0-9]{1,3}(?:,[0-9]{3}){1,4}|[0-9]{1,15})(?:\.[0-9]{1,6})?"
_SCALE = {"thousand": 1000, "million": 1000000, "billion": 1000000000}


@lru_cache(maxsize=6)
def _read(series, year, hour):
    # All records for one year fit on a single page. Only fixed metric IDs and
    # the validated year leave the server. No claim text is sent to the API.
    path = f"/v2/country/all/indicator/{series}?format=json&date={year}&per_page=400&source=2"
    conn = HTTPSConnection("api.worldbank.org", timeout=9)
    try:
        conn.request("GET", path, headers={"Accept": "application/json"})
        reply = conn.getresponse()
        if reply.status != 200:
            raise OSError("World Bank data unavailable")
        meta, records = json.loads(reply.read(500001), parse_float=Decimal)
        if (meta["sourceid"] != "2" or meta["pages"] != 1 or meta["total"] != len(records)
                or not records or not re.fullmatch(r"\d{4}-\d\d-\d\d", meta["lastupdated"])):
            raise OSError("Incomplete World Development Indicators response")
        rows = []
        for r in records:
            if r["countryiso3code"] not in _ECONOMIES:
                continue
            if r["date"] != year or r["indicator"]["id"] != series:
                raise OSError("Indicator or year mismatch")
            if r["value"] is not None and type(r["value"]) not in (int, Decimal):
                raise OSError("Invalid World Bank value")
            rows.append((r["countryiso3code"], r["country"]["value"], r["value"], r["indicator"]["value"]))
        if not rows:
            raise OSError("No economy records returned")
        return rows, meta["lastupdated"], "https://api.worldbank.org" + path
    except (ValueError, TypeError, KeyError, HTTPException) as exc:
        raise OSError("Unexpected World Bank response") from exc
    finally:
        conn.close()


def _parse(text):
    text = re.sub(r"^(?:is it true that |(?:fact[- ]check|claim|verify|check): *)", "", text)
    # Recognize a year only with a temporal marker, so a count is never
    # silently interpreted as a year.
    dates = list(re.finditer(r"\b(?:in|during|for) ([12]\d{3})\b,?|^([12]\d{3})[:,]", text))
    if len(dates) != 1:
        return None
    year = dates[0][1] or dates[0][2]
    body = " ".join((text[:dates[0].start()] + " " + text[dates[0].end():]).split()).strip(",")
    body = re.sub(r" (?:has|had) (?:a )?(?:total )?population of ", "'s population was ", body)
    if re.search(r" (?:residents|inhabitants|people)$", body):
        body = re.sub(r" (?:has|had) ", "'s population was ", body)
    body = re.sub(r"^was (.+?) (above|below|over|under|at least|at most|more than|less than|exactly|about) ",
                  r"\1 was \2 ", body)
    m = re.fullmatch(
        rf"(.+?) (?:(?:was|is|stood at|equaled|equalled) )?(?:({_RELATION}) *)?"
        rf"({_NUMBER})(?: (thousand|million|billion))? *(people|residents|inhabitants|years?|%|percent|per cent)?",
        body)
    if not m:
        raise ValueError("Supply one country indicator, a year, a numerical claim and its unit.")
    subject, relation, written, scale, unit = m.groups()
    if parts := re.fullmatch(rf"(?:the )?({_METRIC}) (?:of|for|in) (.+)", subject):
        metric, country = parts.groups()
    elif parts := re.fullmatch(rf"(.+?)(?:'s|')? ({_METRIC})", subject):
        country, metric = parts.groups()
    else:
        raise ValueError("Supported measures are population, life expectancy at birth, electricity access, urban share and internet usage.")
    indicator, kind = _METRICS[metric]
    if kind == "people" and unit not in (None, "people", "residents", "inhabitants"):
        raise ValueError("Population must be a headcount.")
    if kind != "people" and scale:
        raise ValueError("Only population supports thousands, millions and billions.")
    if kind == "years" and unit not in ("year", "years"):
        raise ValueError("State life expectancy in years.")
    if kind == "%" and unit not in ("%", "percent", "per cent"):
        raise ValueError("State a population share as a percentage.")
    country = country.removeprefix("the ")
    if country in ("congo", "korea") or not 1960 <= int(year) < datetime.now(timezone.utc).year:
        return None
    op = _RELATIONS.get(relation, "~" if scale or kind != "people" else "=")
    return _ALIAS.get(country, country), indicator, kind, year, op, Decimal(written.replace(",", "")), scale


def solve(claim):
    if not isinstance(claim, str) or not claim.strip() or len(claim.encode()) > 256:
        raise ValueError("Use a nonempty claim of up to 256 UTF-8 bytes.")
    text = " ".join(claim.lower().replace("’", "'").split()).rstrip("?.")
    if not any(re.search(rf"\b{metric}\b", text) for metric in (*_METRICS, "people", "residents", "inhabitants")):
        raise ValueError("Use a dated country population, life expectancy, electricity, urban share or internet usage claim.")
    parsed = _parse(text)
    if parsed is None:
        return dict(claim=claim, verdict="Unverified", sources=[],
                    reasoning="Name one unambiguous economy and one completed calendar year from 1960 onward.")
    name, series, unit, year, op, stated, scale = parsed
    rows, revised, source = _read(series, year, int(time.time() // 3600))
    matches = [r for r in rows if name in (r[0].lower(), r[1].lower())]
    if len(matches) != 1 or matches[0][2] is None:
        return dict(claim=claim, verdict="Unverified", sources=[source],
                    reasoning=f"No unique {year} observation matched this economy and indicator in World Bank WDI.")
    code, economy, raw, label = matches[0]
    actual = Decimal(raw)
    factor = Decimal(_SCALE.get(scale, 1))
    target = stated * factor
    if op == "~":
        rounded = (actual / factor).quantize(stated, rounding=ROUND_HALF_UP)
        supported = rounded == stated
        comparison = f"Rounded to the stated precision, {rounded:,} vs {stated:,}" + (f" {scale}" if scale else "")
    else:
        supported = {"=": actual == target, ">": actual > target, "<": actual < target,
                     ">=": actual >= target, "<=": actual <= target}[op]
        comparison = f"Tested {actual:,} {op} {target:,}"
    verdict = "True" if supported else "False"
    return dict(claim=claim, verdict=verdict,
                reasoning=f"World Bank WDI reports {actual:,} {unit} for {economy} in {year} ({label}). "
                          f"{comparison}. Series updated {revised}.",
                sources=[source.replace("/country/all/", f"/country/{code}/"), source])
