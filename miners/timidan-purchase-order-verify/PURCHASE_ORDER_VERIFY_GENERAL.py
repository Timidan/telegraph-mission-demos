"""Check an order against a supplied purchase register. No external ERP lookup."""
import csv
import json
import re
from datetime import date
from decimal import Decimal

EXAMPLE = {
    "po_number": "PO-2231",
    "vendor": "Acme Ltd at USD 42000, approved, within Q3 budget. Register: PO-2231 | Acme Ltd | approved | USD 42000 | Q3 | USD 46000",
}


def _money(value, currency=None):
    match = re.fullmatch(r"(?:([A-Za-z]{3})\s+|([$€£₦])\s*)?(\d{1,3}(?:,\d{3}){1,4}|\d{1,13})(?:\.(\d{1,6}))?", str(value).strip())
    if not match:
        raise ValueError("Supply non-negative amounts with at most six decimals.")
    unit, symbol, whole, fraction = match.groups()
    unit = unit.upper() if unit else None
    symbol = {"€": "EUR", "£": "GBP", "₦": "NGN"}.get(symbol, symbol)
    number = Decimal(whole.replace(",", "") + "." + (fraction or "0"))
    if number > 10**12 or Decimal(str(float(number))) != number:
        raise ValueError("Order amount cannot be represented exactly.")
    if isinstance(currency, str):
        currency = currency.strip().upper()
    if currency is not None and (not isinstance(currency, str) or not re.fullmatch("[A-Z]{3}", currency)
                                 or (unit or symbol) and currency != (unit or symbol)):
        raise ValueError("Use a consistent currency code.")
    return unit or symbol or currency, number


def _label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Supply a non-empty vendor or status.")
    return " ".join(value.split()).casefold()


def _vendor(value):
    # Keep distinct legal suffixes distinct. Allow "Inc." vs "Inc".
    return re.sub(r"\b(inc|co|corp|ltd|plc)\.$", r"\1", _label(value))


def _number(value):
    if type(value) is int and value >= 0:
        return str(value)
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Supply a non-empty purchase order identifier.")
    return value.strip()


def _unique_object(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("Duplicate JSON fields in the order or register.")
    return record


def _json(text):
    return json.loads(text, parse_float=Decimal, object_pairs_hook=_unique_object)


_FIELDS = {
    "po_number": ("po", "po number", "order", "order number", "purchase order", "purchase order number", "po id", "order id", "po no", "order no", "purchase order id"),
    "vendor": ("vendor", "supplier", "vendor name", "supplier name"),
    "amount": ("amount", "total", "po total", "order total", "total amount"),
    "currency": ("currency", "currency code"),
    "status": ("status", "state", "approval", "approval status", "order status", "po status"),
    "budget_line": ("budget line", "cost center", "cost centre", "fund"),
    "available": ("available", "budget available", "available budget", "remaining budget"),
    "register": ("register", "register row", "record", "records", "erp", "erp record", "purchase register", "po register", "order register"),
    "complete": ("complete", "complete register"),
    "as_of": ("as of", "as of date"),
    "effective": ("effective", "effective date", "valid from"),
}
_KEYS = {re.sub("[^a-z]", "", alias): key for key, aliases in _FIELDS.items() for alias in aliases}


def _field(key):
    if not isinstance(key, str):
        raise ValueError("Field names must be strings.")
    return _KEYS.get(re.sub(r"[\s_#.-]", "", key.casefold()))


def _record(pairs):
    result = {}
    for label, value in pairs:
        key = _field(label)
        if not key or key in result:
            raise ValueError("Unknown or repeated order field.")
        result[key] = value
    return result


_TITLE = r"(?:procurement|purchase(?: order)?|purchasing|PO|order|ERP) (?:register|ledger|export)(?: extract)?"
_LEADING_ID = re.compile(r"^[\w./-]+\s*[|;]\s*[A-Za-z_ #.-]{1,30}\s*[:=]")


def _table(text, require_header=False):
    """Read a labeled record, a headered extract, or the original delimited register."""
    if require_header:
        text = re.sub(r"^" + _TITLE + r"[ \t]*\n", "", text, flags=re.I)
    if not require_header and (_LEADING_ID.match(text) or re.match(r"^[A-Za-z_ #.-]{1,30}\s*[:=]", text)):
        rows = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            # A bare ID plus named columns is a labeled record, irrespective of field order.
            if _LEADING_ID.match(line):
                line = "PO: " + line
            parts = re.split(r"\s*[;,|]\s*(?=[A-Za-z_ #.-]{1,30}\s*[:=])", line)
            if any("|" in part or ";" in part for part in parts):
                raise ValueError("Use named fields consistently within the register row.")
            pairs = [re.split(r"\s*[:=]\s*", part, maxsplit=1) for part in parts]
            rows.append(_record(pairs))
        return rows
    first = text.partition("\n")[0]
    delimiter = next((c for c in ("|", "\t", ",", ";") if c in first), ",")
    if delimiter == "|":
        text = text.replace(";", "\n")
    try:
        rows = [[v.strip() for v in row] for row in csv.reader(
            text.splitlines(), delimiter=delimiter, skipinitialspace=True, strict=True) if row]
    except csv.Error as err:
        raise ValueError("Invalid register quoting.") from err
    fields = [_field(v) for v in rows[0]] if rows else []
    header = rows.pop(0) if {"po_number", "vendor"} <= set(fields) else None
    if require_header and not header:
        raise ValueError("An attached table needs purchase order and vendor headers.")
    records = []
    for row in rows:
        if header:
            records.append(_record(zip(header, row, strict=True)))
            continue
        if len(row) not in (2, 3, 4, 6) or not all(row):
            raise ValueError("Use PO | vendor [| status | amount [| budget line | available]].")
        keys = ["po_number", "vendor", "status", "amount", "budget_line", "available"]
        if len(row) >= 3 and re.match(r"^(?:[A-Za-z]{3}\s+|[$€£₦]\s*)?[0-9]", row[2]):
            keys[2], keys[3] = keys[3], keys[2]
        records.append(dict(zip(keys, row)))
    return records


_MARKER = re.compile(r"\b(complete\s+)?(?:(?:purchase(?: order)?|purchasing(?: desk)?|procurement|PO|ERP|reference)\s+)?"
                     r"(?:register(?: rows?| extract)?|records?|ledger|ERP|evidence|reference|confirmation)\s*[:=]\s*", re.I)
_STATUS = r"approved|pending|cancelled|canceled|rejected|open|closed|issued|draft|fulfilled|on hold"


def _text(po, vendor):
    book = re.fullmatch(r"([\w&' -]+)\. (?:the )?(?:buyer['’]s )?signed (?:purchase )?order book "
                        r"(?:lists|records) ([\w/-]+) for ([\w&' -]+?) at ([A-Z]{3} [\d,.]+), "
                        r"(" + _STATUS + r") (\d{4}-\d\d-\d\d)\.?", vendor, re.I)
    if book:
        date.fromisoformat(book[6])
        return dict(po_number=po, vendor=book[1], register=dict(po_number=book[2], vendor=book[3],
                                                               amount=book[4], status=book[5]))
    signed = re.fullmatch(r"([\w/-]+)\. (?:the )?(?:buyer['’]s )?signed (?:purchase )?order "
                          r"(?:lists|names) the (?:sole )?(?:supplier|vendor) as ([\w&' -]+)\.?", po, re.I)
    if signed and re.fullmatch(r"[\w&' -]+", vendor) and not re.search(r"\bat\b", vendor, re.I):
        return dict(po_number=signed[1], vendor=vendor, register=dict(po_number=signed[1], vendor=signed[2]))
    # Separate the asserted identity from one explicit register statement.
    # The source must name its own order, vendor, state and amount.
    amount = r"((?:[A-Z]{3} |[$€£₦])[\d,.]+?)"
    supplier = r"([\w&'’ .-]+?)"
    for part in (po, vendor):
        row = re.fullmatch(
            r"([\w&'’ ./-]+?)[.;] (?:the )?" + _TITLE + r"(?: (?:lists|shows|records|identifies) |\s*:\s*)"
            r"(?:order |purchase order )?([\w./-]+) (?:as )?(" + _STATUS + r") (?:for|to) "
            rf"(?:{supplier} (?:for|at|totalling|totaling) {amount}|"
            rf"{amount} (?:with|from|to) (?:vendor|supplier) {supplier})\.?", part, re.I)
        if row:
            recorded_vendor, recorded_total = (row[4], row[5]) if row[4] else (row[7], row[6])
            if part is po:
                po = row[1]
            else:
                vendor = row[1]
            if (not re.fullmatch(r"[\w./-]+", po) or not re.fullmatch(r"[\w&'’ .-]+", vendor)
                    or re.search(r"\b(?:at|within|budget|status)\b", vendor, re.I)
                    or re.search(r"\b(?:not|never|instead|incorrect|void|disputed)\b", recorded_vendor, re.I)):
                raise ValueError("Supply a single order number, vendor and unqualified register statement.")
            return dict(po_number=po, vendor=vendor,
                        register=dict(po_number=row[2], status=row[3], vendor=recorded_vendor, amount=recorded_total))
    # A dated export can establish the supplier and state, never a missing amount.
    export = re.fullmatch(r"([\w&'’ .-]+?)\s*[|;]\s*" + _TITLE + r":\s*([\w./-]+), "
                          r"(?:supplier|vendor) ([\w&'’ .-]+), (" + _STATUS + r"), (\d{4}-\d\d-\d\d)", vendor, re.I)
    if export and re.fullmatch(r"[\w./-]+", po) and not re.search(r"\b(?:at|within|budget|status)\b", export[1], re.I):
        date.fromisoformat(export[5])
        return dict(po_number=po, vendor=export[1],
                    register=dict(po_number=export[2], vendor=export[3], status=export[4]))
    markers = [(part, match) for part in (po, vendor) for match in _MARKER.finditer(part)]
    if len(markers) == 1:
        part, match = markers[0]
        end, evidence = match.start(), part[match.end():].strip()
        complete = bool(match[1])
        if not evidence:
            raise ValueError("Supply the register records.")
        issued = re.fullmatch(
            r"(?:order |purchase order )?([\w./-]+) (?:was |has been )?(issued|awarded) to ([^;\n|]+?) "
            r"for ((?:[A-Z]{3} |[$€£₦])[\d,.]+?)(?: on (?:\d{4}-\d\d-\d\d|\d{1,2} [a-z]+ \d{4}))?\.?",
            evidence, re.I)
        if issued:
            source = dict(po_number=issued[1], status=issued[2], vendor=issued[3], amount=issued[4])
        else:
            source = _json(evidence) if evidence.startswith(("{", "[")) else _table(evidence)
    elif not markers and (("\n" in po) != ("\n" in vendor)):
        part = po if "\n" in po else vendor
        end = part.index("\n")
        source = _table(part[end:].strip(), require_header=True)
        # A table caption after a divider is not part of the claimed vendor or ID.
        caption = re.search(r"[|;]\s*" + _TITLE + r"\s*$", part[:end], re.I)
        if caption:
            end = caption.start()
        complete = False
    else:
        raise ValueError("Include one explicitly labeled purchase register or ERP record.")
    if part is po:
        po = po[:end].rstrip("., ;|\n")
    else:
        vendor = vendor[:end].rstrip(".,? ;|\n")
    vendor = vendor.strip()
    claim = {"po_number": po, "register": source, "complete": complete}
    if dated := re.fullmatch(r"(.+?)\s+as of\s+(\d{4}-\d\d-\d\d)", po.strip(), re.I):
        claim.update(po_number=dated[1], as_of=dated[2])
    # Parse conditions from the right, so a comma inside a company or amount is preserved.
    budget = re.search(r"(?:,?\s+and\s+|[,;]\s*)within (?:the )?([\w-]+) budget(?: line)?$", vendor, re.I)
    if budget:
        claim["budget_line"] = budget[1]
        vendor = vendor[:budget.start()].strip()
    status = re.search(r"[,;]\s*(?:status\s*[:=]?\s*)?(" + _STATUS + r")$", vendor, re.I)
    if status:
        claim["status"] = status[1]
        vendor = vendor[:status.start()].strip()
    amount = re.search(r"(?:\s+at\s+|[,;]\s*(?:amount|total)\s*[:=]?\s*)(.+)$", vendor, re.I)
    if amount:
        claim["amount"] = amount[1]
        vendor = vendor[:amount.start()].strip()
    claim["vendor"] = vendor
    return claim


def _claim(po, vendor):
    if isinstance(po, str) and po.lstrip().startswith("{"):
        po = _json(po)
    elif isinstance(po, str) and _LEADING_ID.match(po) and not _MARKER.search(po):
        po, = _table(po)
    if isinstance(vendor, str) and vendor.lstrip().startswith("{"):
        vendor = _json(vendor)
    if isinstance(po, dict) and isinstance(vendor, dict):
        raise ValueError("Supply only one embedded claim with a separate register.")
    if isinstance(po, dict):
        claim = _record(po.items())
        # Compare a complete issued row in the PO field with the separately supplied vendor.
        fields = {"po_number", "vendor", "status", "amount"}
        if (fields <= claim.keys() <= fields | {"currency"}
                and _label(claim["status"]) in {"approved", "issued", "fulfilled", "closed"}
                and isinstance(vendor, str) and re.fullmatch(r"[\w&'’., -]+", vendor)
                and not re.search(r"\b(?:at|within|budget|status)\b", vendor, re.I)):
            return dict(po_number=claim["po_number"], vendor=vendor, register=claim)
        if "vendor" in claim and _vendor(claim["vendor"]) != _vendor(vendor):
            raise ValueError("Conflicting vendor names in the order claim.")
        claim["vendor"] = vendor
    elif isinstance(vendor, dict):
        # Only top-level claims can use claim-specific names. A row must
        # still contain a separate recorded supplier and order identifier.
        aliases = {"claimed_vendor":"vendor", "claimed_supplier":"vendor", "orders":"register",
                   "purchase_orders":"register"}
        claim = _record((aliases.get(k, k), v) for k, v in vendor.items())
        if "po_number" in claim and _number(claim["po_number"]) != _number(po):
            raise ValueError("Conflicting order identifiers in the claim.")
        claim["po_number"] = po
    elif isinstance(po, str) and isinstance(vendor, str):
        claim = _text(po, vendor)
    else:
        raise ValueError("Supply an order number, a claimed vendor and a register.")
    return claim


def solve(**params):
    if "register" in params:
        claim = _record(params.items())
    elif set(params) == {"query"} and isinstance(params["query"], str):
        query = re.fullmatch(r"(?:verify |does )?(\S+) (?:exist )?for (?:vendor )?(.+)", params["query"], re.I | re.S)
        if not query:
            raise ValueError("Supply the order to check.")
        claim = _text(query[1], query[2])
    elif set(params) == {"po_number", "vendor"}:
        claim = _claim(params["po_number"], params["vendor"])
    else:
        raise ValueError("Use the order number and vendor fields.")
    number, vendor = _number(claim.get("po_number")), _vendor(claim.get("vendor"))
    if "available" in claim or "effective" in claim or type(claim.get("complete", False)) is not bool:
        raise ValueError("Remaining budget belongs in the register. Completeness must be explicit.")
    rows = claim.get("register")
    if isinstance(rows, str):
        rows = _table(rows.strip(), require_header=True)
    if isinstance(rows, dict):
        rows = [rows]
    if not isinstance(rows, list) or not rows:
        raise ValueError("Include a non-empty register.")
    matches = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Expected a purchase register row.")
        row = _record(row.items())
        if "register" in row or "complete" in row or "as_of" in row:
            raise ValueError("Nested register claims are unsupported.")
        _vendor(row.get("vendor"))
        if _number(row.get("po_number")) == number:
            matches.append(row)
    if "as_of" in claim or any("effective" in r for r in matches):
        if not isinstance(claim.get("as_of"), str) or any(not isinstance(r.get("effective"), str) for r in matches):
            raise ValueError("Supply an as-of date and every matching row's effective date.")
        cutoff = date.fromisoformat(claim["as_of"])
        revisions = [(date.fromisoformat(r["effective"]), r) for r in matches]
        latest = max((day for day, _ in revisions if day <= cutoff), default=None)
        matches = [r for day, r in revisions if day == latest]
    if not matches and claim.get("complete"):
        return {"po_number": number, "verified": False}
    if len(matches) != 1:
        raise ValueError("Need a unique matching order or an explicit complete register.")
    record = matches[0]
    result = {"po_number": number, "vendor": record["vendor"].strip()}
    valid = _vendor(record["vendor"]) == vendor
    if "status" in record:
        status = _label(record["status"])
        if not any(c.isalpha() for c in status):
            raise ValueError("Use a textual order status.")
        result["status"] = record["status"].strip()
    if "status" in claim:
        valid &= _label(claim["status"]) == _label(record.get("status"))
    if "amount" in record:
        currency, amount = _money(record["amount"], record.get("currency"))
        result["amount"] = float(amount)
    elif any(k in claim for k in ("currency", "amount", "budget_line")):
        raise ValueError("The claimed amount or budget needs the register total.")
    if "amount" in claim or "currency" in claim:
        if "currency" in claim and claim["currency"] is None:
            raise ValueError("Supply the claimed currency code.")
        unit, expected = _money(claim.get("amount", 0), claim.get("currency"))
        if unit != currency:
            if not unit or not currency or "$" in (unit, currency):
                raise ValueError("Supply a currency code on both records.")
            valid = False  # Two explicit, different codes disprove an exact match.
        elif "amount" in claim:
            valid &= expected == amount
    if "budget_line" in claim:
        valid &= _label(claim["budget_line"]) == _label(record.get("budget_line"))
        unit, available = _money(record.get("available"), record.get("currency"))
        if unit != currency:
            raise ValueError("Purchase order and budget need the same currency.")
        valid &= amount <= available
    return {**result, "verified": valid}
