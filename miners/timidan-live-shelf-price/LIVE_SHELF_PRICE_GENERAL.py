"""Read Steam's public digital shelf price for an exact title or Steam app ID."""
import json
import re
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from http.client import HTTPSConnection, HTTPException
from urllib.parse import urlencode

EXAMPLE = {"product": "Portal 2", "store": "Steam US"}
MARKETS = {"US":"USD", "GB":"GBP", "CA":"CAD", "AU":"AUD", "DE":"EUR", "FR":"EUR",
           "IN":"INR", "BR":"BRL", "NZ":"NZD", "PL":"PLN", "ZA":"ZAR"}
ALIASES = {"UK":"GB", "USA":"US", "UNITED STATES":"US", "UNITED KINGDOM":"GB",
           "CANADA":"CA", "AUSTRALIA":"AU", "GERMANY":"DE", "FRANCE":"FR",
           "INDIA":"IN", "BRAZIL":"BR", "NEW ZEALAND":"NZ", "POLAND":"PL", "SOUTH AFRICA":"ZA"}


def _get(path, **params):
    conn = HTTPSConnection("store.steampowered.com", timeout=6)
    try:
        conn.request("GET", "/api/" + path + "?" + urlencode(params), headers={"User-Agent":"TelegraphLab/1.0"})
        response = conn.getresponse()
        if response.status != 200 or not response.getheader("Content-Type","").startswith("application/json"):
            raise OSError("Store lookup unavailable")
        stamp = parsedate_to_datetime(response.getheader("Date", ""))
        if not stamp.tzinfo or not -timedelta(minutes=5) <= datetime.now(timezone.utc)-stamp <= timedelta(hours=1):
            raise OSError("Store response outside freshness window")
        raw = response.read(512001)
        if len(raw)>512000:
            raise OSError("Oversize catalog record")
        data = json.loads(raw)
        if not isinstance(data,dict):
            raise OSError("Malformed store response")
        return data
    except (HTTPException, ValueError, TypeError) as exc:
        raise OSError("Invalid store response") from exc
    finally:
        conn.close()


def solve(product, store):
    market = re.fullmatch(r"STEAM\s+(?:STORE\s+)?(?:\(([A-Z ]+)\)|([A-Z ]+))", " ".join(store.upper().split()))
    if not market:
        raise ValueError("Specify Steam and an explicit market, for example Steam US.")
    name = market[1] or market[2]
    cc = ALIASES.get(name, name)
    title = " ".join(product.split())
    if cc not in MARKETS or not 1 <= len(title) <= 120 or "://" in title:
        raise ValueError("Use a supported Steam country and an exact product name or AppID.")
    number = re.fullmatch(r"(?:steam\s+)?app(?:\s*id)?[\s:#]+([1-9]\d{0,8})", title, re.I)
    if number:
        app = int(number[1])
    else:
        data = _get("storesearch/", term=title, cc=cc, l="english")
        matches = {row["id"] for row in data.get("items", []) if isinstance(row,dict) and row.get("type")=="app"
                   and row.get("name","").casefold()==title.casefold() and type(row.get("id")) is int}
        if len(matches)!=1:
            raise ValueError("No single exact app title in Steam search. Supply an explicit Steam AppID.")
        app = matches.pop()
    result = _get("appdetails", appids=app, cc=cc, l="english", filters="basic,price_overview")
    entry = result.get(str(app)) or {}
    item = entry.get("data") or {}
    if not entry.get("success") or item.get("steam_appid")!=app or not item.get("name"):
        raise ValueError("Steam did not confirm this app in the requested market.")
    if not number and item["name"].casefold()!=title.casefold():
        raise ValueError("Product name differs from the current listing.")
    price = item.get("price_overview") or {}
    amount = price.get("final")
    if (item.get("is_free") or type(amount) is not int or not 1<=amount<=10000000
            or price.get("currency")!=MARKETS[cc]):
        raise ValueError("No supported positive retail price for this app and market.")
    return {"price":amount/100, "currency":price["currency"], "product":item["name"],
            "store":"Steam "+cc, "date":datetime.now(timezone.utc).date().isoformat()}
