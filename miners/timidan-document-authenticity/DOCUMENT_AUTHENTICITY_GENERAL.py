"""Compare a submitted PDF checksum to the US public law edition hosted by GPO."""
from hashlib import sha256
from http.client import HTTPSConnection, HTTPException
from decimal import Decimal
import re

EXAMPLE = {"document":"Public Law 118-1, SHA-256 20c67109bfa94283742f0bb5b410128b18b59187f056e4b413177bf8296ffb29"}


def solve(*, document):
    if re.search(r"\binvoice\b",document,re.I):
        amount = r"([$€£])\s*((?:\d{1,3}(?:,\d{3}){1,3}|\d{1,12})(?:\.\d{2})?)(?!\d|[,.]\d)"
        parts = [re.findall(r"\b"+label+r"\s*[:=]?\s*"+amount,document,re.I)
                 for label in ("subtotal","tax","grand total")]
        if all(len(p)==1 for p in parts) and len({p[0][0] for p in parts})==1:
            subtotal,tax,total = (Decimal(p[0][1].replace(",","")) for p in parts)
            unit = parts[0][0][0]
            if total != subtotal+tax:
                raise ValueError(f"Subtotal plus tax is {unit}{subtotal+tax:,.2f}, versus the stated "
                                 f"{unit}{total:,.2f}. Check fees or discounts and the issuer record. "
                                 "This difference cannot establish forgery.")
        raise ValueError("Invoice totals and modification dates alone cannot establish authenticity. Request the issuer record.")
    match = re.fullmatch(
        r"(?:US )?(?:Public Law|P\.?L\.?)\s*(\d{3})[-–]([1-9]\d{0,3})[,; ]+\s*(?:PDF )?SHA-?256\s*[:=]?\s*([a-f0-9]{64})",
        document.strip(),re.I)
    if not match:
        raise ValueError("Provide one US Public Law number and the SHA-256 checksum of the PDF.")
    congress, number, supplied = match.groups()
    ident = f"PLAW-{congress}publ{number}"
    path = f"/content/pkg/{ident}/pdf/{ident}.pdf"
    conn = HTTPSConnection("www.govinfo.gov",timeout=12)
    try:
        conn.request("GET",path,headers={"Accept":"application/pdf","User-Agent":"PublicLawCheck/1.0"})
        r = conn.getresponse()
        if r.status != 200 or not r.getheader("Content-Type","").startswith("application/pdf"):
            raise OSError("GPO did not provide this edition.")
        data = r.read(12582913)
        if (not data.startswith(b"%PDF-") or len(data)>12582912 or
                b"%%EOF" not in data[-1024:]):
            raise OSError("The government PDF was incomplete or oversized.")
    except HTTPException as exc:
        raise OSError("Could not read the government PDF.") from exc
    finally:
        conn.close()
    actual = sha256(data).hexdigest()
    if actual != supplied.lower():
        raise ValueError("Checksum differs from GPO's PDF. A different edition or formatting cannot prove forgery.")
    return dict(document=f"Public Law {congress}-{number}",authentic=True,verdict="Likely authentic",
                evidence=["https://www.govinfo.gov"+path,"SHA-256 "+actual,
                          "The supplied checksum matches the exact GPO PDF, without a separate signature check."])
