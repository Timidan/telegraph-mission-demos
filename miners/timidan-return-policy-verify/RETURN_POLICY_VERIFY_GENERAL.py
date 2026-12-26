"""Check the current standard US returns page on one of two fixed merchant websites."""
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.client import HTTPSConnection, HTTPException
import re

EXAMPLE = {"retailer": "IKEA US (opened)"}
APPLE = ("www.apple.com", "/legal/sales-support/sales-policies/retail_us.html")
IKEA = ("www.ikea.com", "/us/en/customer-service/returns-claims/")


class _Visible(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = False

    def handle_starttag(self, name, attrs):
        if name in ("script", "style"):
            self.skip = True

    def handle_endtag(self, name):
        if name in ("script", "style"):
            self.skip = False

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def _read(host, path):
    client = HTTPSConnection(host, timeout=8)
    try:
        client.request("GET", path, headers={"User-Agent": "TelegraphLogisticsCheck/1.0 (https://sanctions.eval.timidan.xyz)"})
        response = client.getresponse()
        if response.status != 200:
            raise OSError("Merchant returns page unavailable.")
        data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise OSError("Unexpected policy page size.")
        parser = _Visible()
        parser.feed(data.decode("utf-8", "replace"))
        parser.close()
        return " ".join(" ".join(parser.parts).split()).lower()
    except HTTPException as exc:
        raise OSError("Could not read merchant returns page.") from exc
    finally:
        client.close()


def solve(*, retailer):
    if not isinstance(retailer, str):
        raise ValueError("Supply a US merchant name.")
    key = " ".join(retailer.casefold().split())
    if key in {"apple", "apple us", "apple store", "apple store us", "apple retail us"}:
        site, name = APPLE, "Apple Store US"
        pattern = r"with a receipt within (\d+) days of the date you receive the product from apple"
        conditions = ["Standard US direct retail purchase. Count from receipt of the product.",
                      "Receipt, original condition, parts, accessories and packaging required.",
                      "Special exclusions and seasonal extensions are outside this standard window."]
    elif key in {"ikea", "ikea us", "ikea us (opened)", "ikea us (unopened)"}:
        site, name = IKEA, "IKEA US"
        opened = key.endswith("(opened)")
        pattern = (r"return open products within (\d+) days" if opened else
                   r"new and unopened products within (\d+) days")
        conditions = ["Opened items." if opened else "New and unopened items.",
                      "Proof of purchase required. Separate mattress and excluded-item rules apply."]
    else:
        raise ValueError("Use Apple Store US, IKEA US (unopened) or IKEA US (opened).")
    days = set(re.findall(pattern, _read(*site)))
    if len(days) != 1 or not 1 <= int(next(iter(days))) <= 3650:
        raise ValueError("No unique standard return window on the merchant page.")
    return dict(retailer=name, return_window_days=int(days.pop()), conditions=conditions,
                verified=True, sources=["https://" + site[0] + site[1]],
                checked_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
