"""Check a named business against a VAT record supplied directly by EU VIES."""
from datetime import datetime, timezone, timedelta
from http.client import HTTPSConnection, HTTPException
import json
import re

EXAMPLE = dict(vendor="Google Ireland Limited", vat_number="IE6388047V")
COUNTRIES = set("AT BE BG CY CZ DE DK EE EL ES FI FR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK XI".split())


def solve(*, vendor, vat_number):
    name = " ".join(vendor.split())
    code = vat_number.replace(" ", "").upper()
    if not name or len(name) > 160 or not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{5,12}",code) or code[:2] not in COUNTRIES:
        raise ValueError("Supply the full legal name and VAT ID with a VIES country prefix.")
    country, number = code[:2],code[2:]
    path = f"/taxation_customs/vies/rest-api/ms/{country}/vat/{number}"
    conn = HTTPSConnection("ec.europa.eu",timeout=12)
    try:
        conn.request("GET",path,headers={"Accept":"application/json","User-Agent":"CompanyVATVerification/1.0"})
        r = conn.getresponse()
        if r.status != 200 or not r.getheader("Content-Type","").startswith("application/json"):
            raise OSError("VIES did not return a registration record.")
        data = json.loads(r.read(16385))
        checked = datetime.fromisoformat(data["requestDate"])
        if (data["vatNumber"] != number or data["originalVatNumber"] != number or
                abs(datetime.now(timezone.utc)-checked) > timedelta(hours=1)):
            raise OSError("Mismatched or stale VAT result.")
    except (HTTPException,ValueError,TypeError,KeyError) as exc:
        raise OSError("Incomplete VAT result.") from exc
    finally:
        conn.close()
    valid = data.get("isValid")
    if valid is False and data.get("userError") == "INVALID":
        return dict(vendor=name,vat_number=code,valid=False,as_of=data["requestDate"],
                    basis="VIES marked this VAT number invalid for intra-EU transactions.")
    if valid is not True or data.get("userError") != "VALID":
        raise OSError("No definite VAT status.")
    registered = " ".join((data.get("name") or "").split())
    if not any(c.isalpha() for c in registered) or registered.casefold()!=name.casefold():
        raise ValueError("The returned name does not confirm this vendor.")
    return dict(vendor=name,vat_number=code,valid=True,registered_name=registered,as_of=data["requestDate"],
                basis="VIES confirmed the VAT number and returned the same legal name.",
                source="https://ec.europa.eu"+path)
