"""Use ECB first. For missing pairs use a single dated Frankfurter currency table."""
from datetime import datetime, date, timezone
from decimal import Decimal
from xml.etree import ElementTree
import json
import re
from public_data import fetch

EXAMPLE = dict(from_currency="USD", to_currency="EUR", amount="100")

def _ecb():
    root = ElementTree.fromstring(fetch("www.ecb.europa.eu","/stats/eurofxref/eurofxref-daily.xml"))
    day = root.find(".//{*}Cube[@time]")
    if day is None or not 0 <= (datetime.now(timezone.utc).date() - date.fromisoformat(day.get("time"))).days <= 5:
        raise OSError("ECB daily series out of date.")
    rates = {c.attrib["currency"]: Decimal(c.attrib["rate"]) for c in day}
    rates["EUR"] = Decimal(1)
    return rates


def _additional(src, dst):
    host = "api.frankfurter.dev"
    currencies = json.loads(fetch(host, "/v2/currencies"))
    pair = {src, dst}
    if not pair <= {row["iso_code"] for row in currencies if row["type"] == "currency" and row["iso_numeric"]}:
        raise ValueError("Two recognized currency codes required.")
    rows = json.loads(fetch(host, "/v2/rates", base="USD"), parse_float=Decimal)
    today = datetime.now(timezone.utc).date()
    selected = [r for r in rows if r["quote"] in pair - {"USD"} and r["base"] == "USD"]
    if len(selected) != len(pair - {"USD"}) or len({r["date"] for r in selected}) != 1:
        raise ValueError("Missing rates or different reference dates.")
    rates = {"USD":Decimal(1)}
    for row in selected:
        if not 0 <= (today - date.fromisoformat(row["date"])).days <= 5 or row["rate"] <= 0:
            raise ValueError("Stale or invalid reference.")
        rates[row["quote"]] = Decimal(row["rate"])
    if not pair <= rates.keys():
        raise ValueError("Missing currency rate.")
    return rates


def solve(from_currency, to_currency, amount="1"):
    src, dst = (v.strip().upper() for v in (from_currency, to_currency))
    if not all(re.fullmatch("[A-Z]{3}", k) for k in (src, dst)):
        raise ValueError("Three-letter currency codes required.")
    if not re.fullmatch(r"[0-9]{1,16}(?:\.[0-9]{1,16})?(?:[eE][+-]?[0-9]{1,3})?", str(amount)) or not 0 < Decimal(str(amount)) <= 10**15:
        raise ValueError("Provide a positive decimal amount.")
    rates = _ecb()
    if src not in rates or dst not in rates:
        rates = _additional(src, dst)
    result = Decimal(str(amount))*rates[dst]/rates[src]
    if not Decimal("0.01") <= result <= 10**8:
        raise ValueError("Conversion outside the supported response range.")
    return dict(converted_amount=float(round(result, 8)))
