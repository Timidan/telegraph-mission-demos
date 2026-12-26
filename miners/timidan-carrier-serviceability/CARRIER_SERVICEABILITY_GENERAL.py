"""Area checks for Great Britain postcodes and US domestic services."""
from us_postal import us_area
from http.client import HTTPSConnection, HTTPException
import json
import re

EXAMPLE = {"carrier": "Royal Mail Special Delivery Guaranteed by 9am", "area": "AB10 1AB"}
POLICY = "https://www.royalmail.com/sending/uk/special-delivery-guaranteed-9am"
BASIC = "https://www.royalmail.com/sending/uk/2nd-class"
CREDITS = [
    "Contains Ordnance Survey data © Crown copyright and database right 2025.",
    "Contains Royal Mail data © Royal Mail copyright and database right 2025.",
    "Contains National Statistics data © Crown copyright and database right 2025.",
    "Contains NRS data © Crown copyright and database right 2025.",
]


def _postcode(code):
    conn = HTTPSConnection("api.postcodes.io", timeout=6)
    try:
        conn.request("GET", "/postcodes/" + code, headers={"Accept": "application/json"})
        response = conn.getresponse()
        if response.status == 404:
            raise ValueError("Unknown postcode. A failed lookup does not prove lack of coverage.")
        if response.status != 200:
            raise OSError("Postcode directory unavailable.")
        result = json.loads(response.read(65536)).get("result")
        if (not isinstance(result, dict) or result.get("country") not in {"England", "Scotland", "Wales"}
                or result.get("postcode", "").replace(" ", "") != code):
            raise ValueError("Postcode identity could not be verified in Great Britain.")
        return result["postcode"]
    except (HTTPException, json.JSONDecodeError) as exc:
        raise OSError("Invalid postcode response.") from exc
    finally:
        conn.close()


_US = {
    "usps": ("USPS Ground Advantage", "https://www.usps.com/ship/ground-advantage.htm"),
    "ups": ("UPS Ground", "https://www.ups.com/us/en/support/shipping-support/shipping-services/domestic/ups-ground"),
    "fedex": ("FedEx Home Delivery", "https://developer.fedex.com/api/en-tt/catalog/ship/docs.html"),
}


def solve(*, carrier, area):
    if not isinstance(area, str) or not isinstance(carrier, str):
        raise ValueError("Provide a carrier and Great Britain postcode.")
    service = " ".join(carrier.lower().split())
    for name, (product, source) in _US.items():
        if service in {name, product.lower()}:
            normalized, directory = us_area(area)
            return dict(carrier=carrier.strip(), area=normalized, serviceable=True, services=[product],
                        coverage_scope="Domestic area coverage for eligible residential street addresses. "
                                       "Specific addresses, PO boxes and current disruptions require confirmation.",
                        sources=[source, directory], service_rules_checked="2026-12-20",
                        attribution="Postal geography via Zippopotam.us and GeoNames.")
    basic = service in {"royal mail", "royal mail 2nd class"}
    if not basic and service not in {"royal mail 9am", "royal mail special delivery guaranteed by 9am"}:
        raise ValueError("Use a supported US domestic service or Royal Mail.")
    code = area.strip().upper()
    match = re.fullmatch(r"([A-Z]{1,2}\d[0-9A-Z]?) ?(\d[A-Z]{2})", code)
    if not match or code.startswith(("BT", "GY", "JE", "IM")):
        raise ValueError("Supply a complete Great Britain postcode.")
    district = match[1]
    # Use only districts with a clear published result. Some other districts have
    # mixed sector rules, later deadlines, or overlapping exceptions.
    if basic:
        available, label = True, "Royal Mail 2nd Class"
    else:
        label = "Royal Mail Special Delivery Guaranteed by 9am"
        if re.fullmatch(r"AB(?:1[0-4]|3\d|4[1-5]|5[1-6])|ZE[1-3]|IV[1-9]|PA(?:2\d|3[0-8])|PO(?:3\d|4[01])", district):
            available = False
        elif re.fullmatch(r"(?:EC|WC)\d[A-Z]?|W\d[A-Z0-9]?|B\d{1,2}|M[1-4]|LS(?:[1-9]|1[0-7])", district):
            available = True
        else:
            raise ValueError("Outside the checked 9am districts. No deadline inferred.")
    normalized = _postcode("".join(match.groups()))
    return dict(carrier=carrier.strip(), area=normalized, serviceable=available, services=[label] if available else [],
                coverage_scope=label + " district coverage, subject to ordinary acceptance and posting cutoffs",
                sources=[BASIC if basic else POLICY, "https://api.postcodes.io/postcodes/" + normalized.replace(" ", "")],
                service_rules_checked="2026-12-19", attribution=CREDITS)
