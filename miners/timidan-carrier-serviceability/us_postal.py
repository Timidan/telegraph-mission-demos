"""Resolve US postal areas without transmitting a street address."""
from http.client import HTTPSConnection, HTTPException
import json
import re
from urllib.parse import quote

STATES = set("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split())
PRIORITY = "https://www.usps.com/ship/priority-mail.htm"


def us_area(area):
    text = " ".join(area.upper().split())
    text = re.sub(r",? (?:US|USA|UNITED STATES)$", "", text)
    match = re.fullmatch(r"(?:([A-Z][A-Z .'-]{0,50}?),? ([A-Z]{2})(?: (\d{5}))?|(\d{5}))", text)
    if not match:
        raise ValueError("Supply a US ZIP code or a US city and state abbreviation.")
    city, state, code, bare = match.groups()
    if state and state not in STATES:
        raise ValueError("Use a US state abbreviation.")
    if city == "NEW YORK" and state == "NY":
        city = "NEW YORK CITY"
    code = code or bare
    path = "/us/" + (code or state.lower() + "/" + quote(city.lower()))
    conn = HTTPSConnection("api.zippopotam.us", timeout=5)
    try:
        conn.request("GET", path, headers={"Accept":"application/json"})
        response = conn.getresponse()
        if response.status == 404:
            raise ValueError("Unverified area. A failed lookup does not establish an exclusion.")
        if response.status != 200:
            raise OSError("US postal directory unavailable.")
        data = json.loads(response.read(512000))
    except (HTTPException, json.JSONDecodeError) as exc:
        raise OSError("Invalid postal directory response.") from exc
    finally:
        conn.close()
    if data.get("country abbreviation") != "US" or code and code != data.get("post code"):
        raise ValueError("Unverified ZIP identity.")
    for place in data.get("places", []):
        st = place.get("state abbreviation") if code else data.get("state abbreviation")
        town = place.get("place name", "")
        if st in STATES and town and (not city or (city == town.upper() and state == st)):
            return f"{town}, {st}" + (f" {code}" if code else ""), "https://api.zippopotam.us" + path
    raise ValueError("ZIP, city and state could not be matched.")
