"""Match signed ledger postings, or compare an invoice with its order and goods receipt."""
import csv
import calendar
import io
import json
import re
from datetime import date
from decimal import Decimal, localcontext

EXAMPLE = {
    "invoice": "INV-8841 USD 125.50: AX 2 x 50, BX 1 x 20; tax 5.50",
    "ledger": "PO-2231 USD 125.50: AX 2 x 50, BX 1 x 20; tax 5.50 | receipt PO-2231: AX 1, BX 1",
}


def _number(value, signed=False):
    if not re.fullmatch(r"[+-]?\d{1,13}(?:\.\d{1,6})?", str(value)):
        raise ValueError("Supply amounts to six decimal places or fewer.")
    d = Decimal(str(value))
    if abs(d) > 10**12 or (d < 0 and not signed):
        raise ValueError("Amount outside the permitted range.")
    return d


def _amount(record, signed=False):
    amount = _number(record.get("total", record.get("amount")), signed)
    if "amount" in record and "total" in record and _number(record["amount"], signed) != amount:
        raise ValueError("Conflicting total and amount in the same record.")
    return amount


def _unique_object(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("Duplicate JSON fields in reconciliation evidence.")
    return record


def _parse_lines(text, receipt=False):
    lines = []
    for segment in text.split(","):
        item = re.fullmatch(r"([\w.-]+)\s+([\d.]+)" + ("" if receipt else r"\s*[x×]\s*([\d.]+)"), segment.strip())
        if not item:
            raise ValueError("Supply SKU quantity x price, or SKU quantity for receipts.")
        lines.append(dict(zip(("sku", "qty", "unit_price"), item.groups())))
    return lines


def _document(text, posting=False):
    text = text.strip()
    if posting:
        text = re.sub(r"^(?:accounts payable|ledger|posted)\s*:\s*", "", text, flags=re.I)
    # Keep labels and separators outside the two money tokens. A colon after
    # the money starts the item list, whereas one after a label is punctuation.
    label = r"for|(?:total|amount)(?: due| payable)?" + (r"|posted(?: amount| total)?" if posting else "")
    match = re.fullmatch(
        r"(?:(?:invoice|ref(?:erence)?)\b(?:\s*[:#]\s*|\s+))?([\w./-]+)(?:\s*[,;:|]\s*|\s+)"
        rf"(?:(?:{label})(?:\s*:\s*|\s+))?(\S+)\s+([^\s:]+)(?:\s*:\s*(.+))?",
        text, re.I)
    if not match:
        raise ValueError("Supply an ID, currency and total, e.g. INV-12 USD 150.00.")
    ref, currency, total, body = match.groups()
    if total.isalpha():
        currency, total = total, currency
    if (not re.fullmatch(r"[A-Za-z]{3}", currency)
            or not re.fullmatch(r"[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?", total)):
        raise ValueError("Supply one three-letter currency and an explicit amount.")
    doc = dict(id=ref, currency=currency.upper(), total=total.replace(",", ""))
    if body:
        if posting:
            raise ValueError("Supply signed ledger amounts without unchecked item details.")
        lines, sep, tax = body.partition(";")
        doc["lines"] = _parse_lines(lines)
        if sep:
            doc["tax"] = tax.strip().removeprefix("tax ")
    return doc


_UNSIGNED = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
_MONEY = rf"(?-i:[A-Z]{{3}}) {_UNSIGNED}"
_REF = r"[\w-]+(?:/[\w-]+)*"
_DAY = r"(?:\d{4}-\d\d-\d\d|\d{1,2} [A-Za-z]+ \d{4})"


def _clauses(text):
    return re.split(r"[.;] +", " ".join(text.split()).rstrip("."))


def _invoice_statement(text):
    # Normalize labelled fields before interpreting the billing statement.
    text = re.sub(r"(?<=\d), payable in (?:two|three|four|\d+) install?ments?\.?$", "", text, flags=re.I)
    text = re.sub(r"\s*[|\n]\s*(?=(?:invoice|bill|(?:grand )?total|amount due)\b)", " ", text, flags=re.I)
    first, *notes = _clauses(text)
    if re.search(r"\b(?:draft|void(?:ed)?|cancell?ed|credit|pending|estimate|pro ?forma|revised|not|never|"
                 r"duplicate|disputed|withdrawn|superseded|unissued|proposed|invalid)\b", first, re.I):
        raise ValueError("An issued invoice with one unambiguous amount is required.")
    # A named vendor in either a narrative or a pipe-delimited row remains binding.
    stated = re.fullmatch(rf"(?:the )?(?:amount|total)(?: due)? on (?:invoice|bill) #?({_REF})"
                          rf"(?: from ([a-z&' -]+?))? (?:is|was) ({_MONEY})", first, re.I)
    if stated and not notes:
        record = _document(f"{stated[1]} {stated[3]}")
        if stated[2]:
            record["vendor"] = stated[2]
        return record
    first = re.sub(r"^(?:compare|check|reconcile) (?:the (?:gross )?charge for )?", "", first, flags=re.I)
    item = re.fullmatch(rf"(?:(?:invoice|bill) #?)?({_REF}) \| ([a-z&' -]+?) (?:total|amount)(?: due)?:? ({_MONEY})", first, re.I)
    if item and not notes:
        return dict(_document(f"{item[1]} {item[3]}"), vendor=item[2])
    first = re.sub(r" (?:with|against) (?:our |the )?posted (?:costs|charges|expenses|entries)$", "", first, flags=re.I)
    if notes and re.fullmatch(rf"(?:the )?(?:invoice |bill )?total(?: due)?(?: is|:)? {_MONEY}", notes[0], re.I):
        first += ", " + notes.pop(0)
    complete = False
    for note in notes:
        if re.fullmatch(r"no (?:tax|vat) (?:or|and) (?:other |additional )?(?:fees|charges)", note, re.I):
            complete = True
        elif re.fullmatch(r"does (?:the |this )?(?:amount billed|invoice|total|charge) (?:match|agree with) "
                          r"(?:the )?(?:amount recorded in )?(?:[a-z' -]+ )?(?:ledger|books|entry|posting)\?", note, re.I):
            continue
        elif re.fullmatch(r"do (?:the |these )?payments cover (?:it|the invoice)(?: exactly| in full)?\?", note, re.I):
            continue
        elif not re.fullmatch(r"(?:is (?:it|this invoice) paid(?: in full)?\?|(?:please )?(?:give|show|calculate|report) "
                              r"(?:the )?(?:difference|balance|discrepancy)(?: as (?:the )?invoice (?:amount|total) "
                              r"(?:less|minus) (?:the )?(?:net )?payments)?)", note, re.I):
            raise ValueError("Unresolved qualification to the invoice amount.")
    billed = re.fullmatch(rf"([a-z&' -]+) (?:billed|invoiced|charged) ([a-z&' -]+) ({_MONEY})(?: for [a-z&' -]+)? "
                          rf"(?:on|under|for) (?:invoice|bill) #?({_REF})", first, re.I)
    if billed:
        return dict(_document(f"{billed[4]} {billed[3]}"), vendor=billed[1], customer=billed[2])
    first = re.sub(rf"(?<=\w) dated {_DAY}\b", "", first, flags=re.I)
    amount_label = r"(?:for|(?:the )?(?:invoice |bill |grand )?(?:totals?|amount)(?: due)?(?: is|:)?|amounts to|comes to)"
    first = re.sub(rf"^((?:invoice|bill) #?{_REF}) from ([a-z&' -]+?),? (?:is )?"
                   rf"(?={amount_label} {_MONEY}$)", r"\2 \1 ", first, flags=re.I)
    if direct := re.fullmatch(rf"([a-z&' -]+) (?:invoice|bill) #?({_REF}) (?:bills|charges) "
                               rf"([a-z&' -]+) ({_MONEY})(?: in total)?", first, re.I):
        return dict(_document(f"{direct[2]} {direct[4]}"), vendor=direct[1], customer=direct[3])
    match = re.fullmatch(rf"(?:([a-z&' -]+) )?(?:invoice|bill) #?({_REF})(?: for [a-z&' -]+,|,?) "
                         rf"{amount_label} (.+)", first, re.I)
    if not match:
        raise ValueError("Supply one invoice reference and its charges.")
    vendor, ref, terms = match.groups()
    if re.fullmatch(_MONEY, terms):
        record = _document(f"{ref} {terms}")
        if vendor:
            record["vendor"] = vendor
        return record
    item = re.fullmatch(rf"(\d+) ([a-z -]+) (?:at|@) ({_MONEY})(?: each)?"
                        rf"(?: (?:plus|\+) ({_MONEY}) (?:for )?(delivery|shipping|freight|handling))?", terms, re.I)
    if not item or not complete:
        raise ValueError("Supply a unique invoice with one total or complete quantities, charges and tax treatment.")
    qty, description, unit, extra, label = item.groups()
    currency, price = unit.replace(",", "").split()
    lines = [dict(sku=description, qty=qty, unit_price=price)]
    total = _number(qty) * _number(price)
    if extra:
        code, fee = extra.replace(",", "").split()
        if currency != code:
            raise ValueError("Cannot add charges in another currency.")
        lines.append(dict(sku=label, qty=1, unit_price=fee))
        total += _number(fee)
    return dict(id=ref, currency=currency, total=total, lines=lines)


def _payment_statements(text):
    entries = []
    line = " ".join(text.split()).removesuffix(".")
    if not re.search(r"\b(?:not|never|pending|reversed|void|disputed|draft|provisional)\b", line, re.I):
        single = re.fullmatch(rf"(?:the )?(?:only|sole|single) posted (?:entry|amount|payment|charge) "
                              rf"(?:for|against) (?:invoice )?({_REF})(?: in (?:the )?(?:(?:purchases|payments|"
                              rf"accounts payable) )?(?:ledger|journal))? (?:is|was|totals) ({_MONEY})", line, re.I)
        if single:
            return {"entries": [_document(f"{single[1]} {single[2]}", posting=True)]}
        posted = re.fullmatch(rf"(?:accounts payable|ledger|journal|AP) (?:posted|recorded) ({_MONEY}) "
                              rf"(?:against|for|to) (?:invoice )?({_REF})(?: for ([a-z&' -]+))?", line, re.I)
        journal = re.fullmatch(rf"(?:journal|ledger) entry for (?:invoice )?({_REF}): "
                               rf"(?:([a-z&' -]+), )?({_MONEY}) posted", line, re.I)
        if posted or journal:
            amount, ref, vendor = posted.groups() if posted else (journal[3], journal[1], journal[2])
            row = _document(f"{ref} {amount}", posting=True)
            if vendor:
                row["vendor"] = vendor
            return {"entries": [row]}
        applied = re.fullmatch(rf"(?:payments? )?applied to (?:invoice )?({_REF}): "
                               rf"({_MONEY}(?:(?:, | and | \+ ){_MONEY})*)", line, re.I)
        if applied:
            return {"entries": [_document(f"{applied[1]} {item}", posting=True)
                                for item in re.split(r", | and | \+ ", applied[2], flags=re.I)]}
    counts = {"one": 1, "two": 2, "three": 3, "four": 4}
    reversed_once = False
    text = re.sub(r"^Has (?:this|the) invoice been paid(?: in full)?\?\s+(?=(?:our |the )?complete payments ledger\b)", "", text, flags=re.I)
    clauses = _clauses(text)
    if len(clauses) == 3 and re.fullmatch(r"there (?:are|were) no other payments, refunds or adjustments", clauses[2], re.I):
        account = re.fullmatch(rf"([a-z&' -]+) account, invoice ({_REF})", clauses[0], re.I)
        posted = re.fullmatch(rf"(?:we )?posted ({_MONEY}) for this invoice", clauses[1], re.I)
        if account and posted:
            return {"entries":[dict(_document(f"{account[2]} {posted[1]}", posting=True), vendor=account[1])]}
    if re.fullmatch(r"Does (?:it|this) (?:match|agree with) the invoice\?|There were no credits or write-offs|"
                    r"There (?:are|were) no other entries(?: or adjustments)?(?: for (?:this invoice|it))?", clauses[-1], re.I):
        clauses.pop()
    if len(clauses) == 2 and (vendor := re.fullmatch(r"accounts payable[:,] ([a-z&' -]+)", clauses[0], re.I)):
        bill = re.fullmatch(rf"(?:the )?(?:only |single )?(?:posting|entry) for (?:invoice )?({_REF}) "
                            rf"(?:is |was )?(?:a )?(?:supplier bill|charge|invoice) (?:for |of )?({_MONEY})", clauses[1], re.I)
        if bill:
            return {"entries": [dict(_document(f"{bill[1]} {bill[2]}", posting=True), vendor=vendor[1])]}
    # Each journal posting needs its own reference and a currency in the row or header.
    journal = re.fullmatch(r"(?:[a-z-]+ ){0,6}(?:journal|ledger) in ((?-i:[A-Z]{3}))|"
                           r"(?:AP|accounts payable|purchases) (?:journal|ledger) for ([a-z&' -]+)", clauses[0], re.I) if clauses else None
    if journal or clauses and re.match(rf"(?:we )?(?:booked|posted|recorded) {_MONEY} ", clauses[0], re.I):
        currency, vendor = journal.groups() if journal else (None, None)
        if re.search(r"\b(?:not|never|draft|pending|reversed|credits?|void|unposted|proposed|cancelled|estimated|"
                     r"missing|incomplete|provisional|reversal|duplicate|refund|adjustment|excluded|disputed)\b", text, re.I):
            raise ValueError("Supply final posted charges without reversals or adjustments.")
        for clause in clauses[1:] if journal else clauses:
            # Attribution establishes the reference but does not prove a charge was posted.
            if other := re.fullmatch(rf"(?:(?:a|the) )?(?:separate )?({_MONEY}) (?:charge|amount) "
                                     rf"belongs to (?:invoice|bill) #?({_REF})", clause, re.I):
                entries.append(dict(id=other[2], status="unconfirmed"))
                continue
            if re.fullmatch(r"(?:we )?(?:split|allocate) (?:bills|costs|expenses) by (?:department|team|project)|"
                            r"(?:these are the )?complete postings(?: for the (?:day|week|month|quarter|year))?", clause, re.I):
                continue
            for part in re.split(r", (?:and )?| and ", clause, flags=re.I):
                actor = r"(?:[a-z-]+ ){0,4}" if currency else r"(?:we )?"
                row = re.fullmatch(actor + rf"(?:booked|posted|recorded) (?:((?-i:[A-Z]{{3}})) )?({_UNSIGNED}) "
                                   rf"(?:against|for|to) (?:(?:invoice|bill) )?({_REF})(?: on (\d{{4}}-\d\d-\d\d))?"
                                   r"(?: from ([a-z&' -]+))?", part, re.I)
                if not row or not (row[1] or currency) or row[1] and currency and row[1] != currency:
                    raise ValueError("Each journal posting must state one amount and one invoice.")
                if row[4]:
                    date.fromisoformat(row[4])
                entry = _document(f"{row[3]} {row[1] or currency} {row[2]}", posting=True)
                if vendor and row[5] and vendor.casefold() != row[5].casefold():
                    raise ValueError("Conflicting posting supplier.")
                if vendor or row[5]:
                    entry["vendor"] = vendor or row[5]
                entries.append(entry)
        return {"entries": entries}
    # A charge can reconcile to an accounts payable entry without proving payment.
    if len(clauses) == 1:
        charge = re.fullmatch(rf"(?:our |the |([a-z&' -]+)['’]s )?(?:complete )?"
                              rf"(?:(?:accounts payable|purchases) ledger|[a-z-]+ account)(?: for {_DAY})? "
                              rf"(?:shows|lists|records) (?:one|a(?: single)?) charge of ({_MONEY}) (?:for|from|against) "
                              rf"([a-z&' -]+?) (?:(?:under|against) (?:invoice )?|invoice )#?({_REF})", clauses[0], re.I)
        if charge:
            row = _document(f"{charge[4]} {charge[2]}", posting=True)
            return {"entries": [dict(row, vendor=charge[3], customer=charge[1])]}
        ledger = re.fullmatch(r"(?:our |the )?complete payments ledger(?: for ([a-z&' -]+))? "
                              r"(?:shows|lists|records) (.+)", clauses[0], re.I)
        if ledger and " against " in ledger[2].lower():
            for group in re.split(r",? plus |; ", ledger[2], flags=re.I):
                part = re.fullmatch(rf"({_MONEY}(?:(?:, | and ){_MONEY})*) against (?:invoice )?({_REF})", group, re.I)
                if not part:
                    raise ValueError("Each payment group needs one explicit invoice reference.")
                for amount in re.findall(_MONEY, part[1]):
                    row = _document(f"{part[2]} {amount}", posting=True)
                    if ledger[1]:
                        row["vendor"] = ledger[1]
                    entries.append(row)
            return {"entries": entries}
    if not clauses:
        raise ValueError("Supply ledger evidence.")
    if re.fullmatch(r"(?:there are )?no other (?:entries|payments)", clauses[-1], re.I):
        clauses.pop()
    for clause in clauses:
        payment = re.fullmatch(rf"(?:(?:our|the) )?(?:([a-z]+) )?ledger (?:shows|lists|records) "
                               rf"(?:one|a single) payment of ({_MONEY}) (?:against|for) (?:invoice )?({_REF})"
                               rf"(?: on ({_DAY}))?", clause, re.I)
        if payment and (not payment[1] or payment[1].title() in calendar.month_name):
            clause = f"posted payment for {payment[3]}: {payment[2]}" + (f" on {payment[4]}" if payment[4] else "")
        clause = re.sub(r"^(?:the )?(?:complete )?(?:(?:receipts|payments) )?ledger (?:shows|lists|records) ", "", clause, flags=re.I)
        clause = re.sub(r"^we (received|posted) ((?:(?:one|two|three|four|\d+) )?)(?=payments?\b)",
                        r"\2\1 ", clause, flags=re.I)
        if reversed_once and re.fullmatch(r"(?:the|that) reversal (?:has )?posted(?: too)?", clause, re.I):
            continue
        count = None
        if m := re.fullmatch(r"(?:the )?(?:only |single )?(?:entry|posting) in (?:the )?"
                             rf"(?:accounts payable|AP|ledger) for (?:invoice )?({_REF}) (?:is|was|records a total of) ({_MONEY})", clause, re.I):
            ref, amounts = m.groups()
        elif m := re.fullmatch(rf"(?:for|against) (?:invoice )?({_REF})[,:]? (?:we )?(?:posted|cleared|received) (.+)", clause, re.I):
            ref, amounts = m.groups()
        elif m := re.fullmatch(rf"(?:(one|two|three|four|\d+) )?(?:received|cleared|posted) (?:payments?|receipts?) "
                               rf"(?:for|against) (?:invoice )?({_REF})[,:] (.+)", clause, re.I):
            count, ref, amounts = m.groups()
        elif m := re.fullmatch(rf"(?:the )?({_MONEY}) (?:received|cleared|posted)(?: the same day)? "
                               rf"(?:was )?(?:for|against) (?:invoice )?({_REF})", clause, re.I):
            amounts, ref = m.groups()
        elif m := re.fullmatch(rf"(?:(?:the bank|we) )?(?:then )?reversed ({_MONEY})(?: (?:of|from) "
                               r"the (first|second|third|fourth) payment)?", clause, re.I):
            if reversed_once or len({row["id"] for row in entries}) != 1:
                raise ValueError("The reversal must refer to one invoice.")
            ref = entries[0]["id"]
            reversal = _document(f"{ref} {m[1]}", posting=True)
            index = ("first", "second", "third", "fourth").index(m[2].lower()) if m[2] else None
            if index is not None and index >= len(entries):
                raise ValueError("Missing reversed payment.")
            source = entries if index is None else [entries[index]]
            if any(row["currency"] != reversal["currency"] for row in entries) or _amount(reversal) > sum(map(_amount, source)):
                raise ValueError("Reversal does not fit the supplied payments.")
            reversal["total"] = -_amount(reversal)
            entries.append(reversal)
            reversed_once = True
            continue
        else:
            raise ValueError("Each payment must have a clear status and invoice reference.")
        parts = re.split(r", (?:and )?| and ", amounts, flags=re.I)
        if count and len(parts) != (int(count) if count.isdigit() else counts[count.lower()]):
            raise ValueError("Incomplete payment list.")
        for part in parts:
            money = re.fullmatch(rf"({_MONEY})(?: on (?:\d{{1,2}} [a-z]+(?: \d{{4}})?|\d{{4}}-\d\d-\d\d))?", part, re.I)
            if not money:
                raise ValueError("Ambiguous payment amount.")
            entries.append(_document(f"{ref} {money[1]}", posting=True))
    return {"entries": entries}


def _table(text):
    header = text.splitlines()[0]
    delim = next((s for s in ("|","\t",";") if s in header), ",")
    return csv.reader(io.StringIO(text), delimiter=delim, strict=True)


def _invoice_table(heading, text):
    vendor, ref, currency = heading.groups()
    try:
        table = _table(text)
        fields = [s.strip().lower() for s in next(table)]
        if sorted(fields) != ["amount","item"]:
            raise ValueError("Expected one item and one line amount column.")
        lines, total = [], None
        for cells in table:
            row = dict(zip(fields, (s.strip() for s in cells), strict=True))
            if total is not None or not re.fullmatch(_UNSIGNED,row["amount"]):
                raise ValueError("Provide unsigned line amounts and a single final total.")
            amount = row["amount"].replace(",","")
            if row["item"].casefold() in ("total","grand total","total due"):
                total = amount
            else:
                lines.append(dict(sku=row["item"],qty=1,unit_price=amount))
        if total is None or not lines:
            raise ValueError("The invoice needs items and a final total.")
        return dict(id=ref,currency=currency,total=total,vendor=vendor,lines=lines)
    except (csv.Error,StopIteration) as exc:
        raise ValueError("Malformed invoice table.") from exc


def _record_csv(text, ledger):
    # The amount column already carries the sign. A credit column needs an account convention.
    try:
        title = re.match(r"^([a-z&' -]+) (?:accounts )?receivables?, (?:all )?posted payments(?: for this invoice)?\r?\n", text, re.I)
        scope = re.match(rf"^(?:purchases|ledger|expenses|payments) in ((?-i:[A-Z]{{3}})), "
                         rf"(?:all |posted )?(?:postings|entries|payments) for (?:invoice )?({_REF})\r?\n",text,re.I)
        journal = re.match(rf"^(?:purchases? journal, {_DAY}|(?:AP|accounts payable|purchases)"
                           r"(?: (?:extract|journal|ledger))?(?: \(((?-i:[A-Z]{3}))\))?)\r?\n", text, re.I)
        receipt = re.match(r"^([a-z&' -]+) receipts in ((?-i:[A-Z]{3}))\. All entries posted\.\r?\n", text, re.I)
        if title or scope or journal or receipt:
            if not ledger:
                raise ValueError("A posting group is not an invoice.")
            text = text[(title or scope or journal or receipt).end():]
        rows = _table(text)
        aliases = {"invoice":"invoice_number", "invoice_id":"invoice_number", "invoice_no":"invoice_number", "reference":"invoice_number",
                   "supplier":"vendor", "payment_id":"entry_id", "posted_date":"date"}
        fields, currency = [], None
        amount_label = r"(?:amount(?:_paid)?|payment|paid|net_posting)" if ledger else r"(?:invoice_)?total"
        for cell in next(rows):
            label = cell.strip().lower().replace(" ", "_")
            amount = re.fullmatch(amount_label + r"(?:_?\(([a-z]{3})\)|_([a-z]{3}))?", label)
            if amount:
                currency = (amount[1] or amount[2] or "").upper()
                label = "amount"
            fields.append(aliases.get(label,label))
        heading_code = (scope or journal)[1] if scope or journal else receipt[2] if receipt else None
        if heading_code:
            if currency and currency != heading_code:
                raise ValueError("Conflicting currency headings.")
            currency = heading_code
        required = {"invoice_number","amount"}
        optional = {"vendor", "date", "currency"}
        if ledger:
            optional.update(("entry_id", "status", "account"))
        if (len(fields) != len(set(fields)) or not required <= set(fields)
                or set(fields) - required - optional):
            raise ValueError("Use a single signed amount column, invoice_number and currency.")
        entries = []
        for row in rows:
            if not row:
                continue
            if len(row) != len(fields):
                raise ValueError("Posting fields do not match the CSV header.")
            record = dict(zip(fields, (value.strip() for value in row)))
            if scope and record["invoice_number"] != scope[2]:
                raise ValueError("Reference disagrees with posting group.")
            if "date" in record:
                date.fromisoformat(record.pop("date"))
            if re.fullmatch(_MONEY, record["amount"]):
                code, record["amount"] = record["amount"].split()
                if record.setdefault("currency", code) != code:
                    raise ValueError("Currency in amount disagrees with the record.")
            if not currency and "currency" not in record:
                raise ValueError("Supply a currency on every amount or in the column heading.")
            if currency and record.setdefault("currency", currency) != currency:
                raise ValueError("Currency in the posting conflicts with the amount heading.")
            supplier = title or receipt
            if supplier and record.setdefault("vendor",supplier[1]).casefold() != supplier[1].casefold():
                raise ValueError("Conflicting supplier names in the ledger.")
            if re.fullmatch(r"[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?", record["amount"]):
                record["amount"] = record["amount"].replace(",", "")
            entries.append(record)
        if not ledger:
            if len(entries) != 1:
                raise ValueError("Supply exactly one invoice row.")
            return entries[0]
        return {"entries": entries}
    except (csv.Error, StopIteration) as exc:
        raise ValueError("Malformed record CSV.") from exc


def _decode(value, ledger=False):
    if not isinstance(value, str):
        return value
    value = value.strip()
    if value.startswith(("{", "[")):
        return json.loads(value, parse_float=Decimal, object_pairs_hook=_unique_object)
    # Match labelled reference, supplier and amount, in any order. A row
    # must be entirely accounted for before interpreting it as a posting.
    label = r"posted(?: amount)?|amount paid|paid|amount" if ledger else r"total(?: due)?|amount(?: due)?"
    parts = re.split(r"\s*[|;]\s*|,\s*(?=[a-z]+[:= ])", value, flags=re.I)
    if 2 <= len(parts) <= 3 and not re.search(
            r"\b(?:draft|cancelled|credit|pending|revised|not|never|duplicate|disputed|void|invalid)\b", value, re.I):
        labels = {"id":rf"(?:ref(?:erence)?|invoice(?: number| id| no)?)\s*(?:[:#=]\s*| )({_REF})",
                  "vendor":r"(?:vendor|supplier)\s*(?:[:=]\s*| )([a-z&' -]+)",
                  "amount":rf"(?:{label})\s*(?:[:=]\s*| )({_MONEY})"}
        pairs = [(key, m[1]) for part in parts for key, pattern in labels.items()
                 if (m := re.fullmatch(pattern, part, re.I))]
        if len(pairs) == len(parts):
            fields = _unique_object(pairs)
            if {"id","amount"} <= fields.keys():
                row = _document(f"{fields['id']} {fields['amount']}", posting=ledger)
                if "vendor" in fields:
                    row["vendor"] = fields["vendor"]
                return {"entries":[row]} if ledger else row
    if ledger:
        posting = re.fullmatch(rf"([a-z&' -]+?)\s*\|\s*({_REF})\s*\|\s*({_MONEY})\s*\|\s*posted", value, re.I)
        if posting:
            row = _document(f"{posting[2]} {posting[3]}", posting=True)
            return {"entries":[dict(row, vendor=posting[1])]}
    if not ledger:
        # One labelled record, with the same reference and amount checks as a JSON invoice.
        fields = [part.partition(":") for part in re.split(r"[;|\n]", value)]
        if len(fields) >= 3 and all(sep and val.strip() for _, sep, val in fields):
            record = _unique_object([("invoice_number" if key.strip().lower() == "invoice" else key.strip().lower(),
                                      val.strip()) for key, _, val in fields])
            if set(record) <= {"invoice_number", "invoice_id", "id", "reference", "currency", "amount", "total", "vendor"}:
                return record
        heading, _, table = value.partition("\n")
        title = re.fullmatch(rf"([a-z&' -]+) (?:invoice|bill) #?({_REF}) \(((?-i:[A-Z]{{3}}))\)", heading.strip(), re.I)
        if table and title and not re.search(r"\b(?:draft|pending|void|cancelled|revised|credit)\b",heading,re.I):
            return _invoice_table(title,table)
        if table and re.search(r"[,|;\t]", heading) and re.search(r"(?:^|\b|_)total(?:\b|_)", heading, re.I):
            return _record_csv(value, ledger=False)
        try:
            return _document(value)
        except ValueError:
            return _invoice_statement(value)
    header, _, body = value.partition("\n")
    applied = re.fullmatch(rf"payments applied(?: in full)? to (?:invoice )?({_REF}), ((?-i:[A-Z]{{3}}))", header, re.I)
    if applied and body:
        entries = []
        for line in body.splitlines():
            row = re.fullmatch(rf"(\d{{1,2}} [a-z]{{3,9}}|{_DAY})\s*\|\s*(deposit|balance|payment|install?ment)\s*\|\s*({_UNSIGNED})", line, re.I)
            if not row:
                raise ValueError("Expected one dated payment per line.")
            entries.append(dict(id=applied[1], currency=applied[2], amount=row[3].replace(",", ""),
                                entry_id=row[1]+" "+row[2].lower()))
        return {"entries": entries}
    if "\n" in value and any(re.search(r"\b(?:reference|invoice(?:[ _](?:number|id|no))?)\b", s, re.I)
                            and re.search(r"(?:amount|payment|paid|net[ _]posting)(?:\b|_)",s,re.I) and re.search(r"[,|;\t]",s)
                            for s in value.splitlines()[:2]):
        return _record_csv(value, ledger=True)
    if not re.search(r"\|\s*(?:goods )?receipt\b", value, re.I):
        try:
            return {"entries": [_document(row, posting=True) for row in re.split(r"[;\n]", value) if row.strip()]}
        except ValueError:
            return _payment_statements(value)
    order, receipt = value.split("|", 1)
    match = re.fullmatch(r"(?:goods )?receipt\s+([\w./-]+):\s*(.+)", receipt.strip(), re.I)
    if not match:
        raise ValueError("Supply the receipt's PO number and received quantities.")
    return {"po": _document(order), "receipt": {"po_number": match[1], "lines": _parse_lines(match[2], True)}}


def _items(doc, receipt=False):
    if not isinstance(doc, dict) or not isinstance(doc.get("lines"), list) or not doc["lines"]:
        raise ValueError("Supply itemized invoice, order and receipt lines.")
    items = {}
    for line in doc["lines"]:
        sku = line.get("sku") if isinstance(line, dict) else None
        if not isinstance(sku, str) or not sku.strip() or sku in items:
            raise ValueError("Supply one line per distinct SKU in each document.")
        if set(line) - {"sku", "quantity", "qty", "unit_price"} or ("quantity" in line and "qty" in line):
            raise ValueError("Use quantities and net unit prices with document-level tax.")
        qty = _number(line.get("qty", line.get("quantity")))
        items[sku] = (qty, None if receipt else _number(line.get("unit_price")))
    return items


def _check_total(label, doc, items, errors):
    tax = _number(doc.get("tax", 0))
    with localcontext() as ctx:
        ctx.prec = 48
        computed = sum(q * price for q, price in items.values()) + tax
    total = _amount(doc)
    if computed != total:
        errors.append(f"{label} line sum plus tax {computed} differs from total {total}")
    return tax


def _check_order(invoice, ledger, errors):
    order, receipt = ledger.get("po"), ledger.get("receipt")
    billed, ordered, received = _items(invoice), _items(order), _items(receipt, True)
    po = order.get("po_number", order.get("id"))
    if not isinstance(po, str) or not po.strip() or not isinstance(receipt.get("po_number"), str) or not receipt["po_number"].strip():
        raise ValueError("Order and goods receipt need a PO reference.")
    if receipt["po_number"] != po or invoice.get("po_number", po) != po:
        errors.append(f"PO reference mismatch with {po}")
    if invoice["currency"] != order.get("currency"):
        raise ValueError("Cannot compare different or missing currencies.")
    for sku in sorted(billed.keys() | ordered.keys() | received.keys()):
        missing = [label for label, lines in (("invoice", billed), ("PO", ordered), ("receipt", received)) if sku not in lines]
        if missing:
            errors.append(f"{sku} missing from {', '.join(missing)}")
            continue
        if not billed[sku][0] == ordered[sku][0] == received[sku][0]:
            errors.append(f"{sku} quantities billed {billed[sku][0]}, ordered {ordered[sku][0]}, received {received[sku][0]}")
        if billed[sku][1] != ordered[sku][1]:
            errors.append(f"{sku} unit price billed {billed[sku][1]}, ordered {ordered[sku][1]}")
    invoice_tax = _check_total("invoice", invoice, billed, errors)
    order_tax = _check_total(po, order, ordered, errors)
    if invoice_tax != order_tax:
        errors.append(f"tax billed {invoice_tax}, ordered {order_tax}")
    return po, _amount(order)


def _reference(row):
    keys = [row[k] for k in ("invoice_number", "invoice_id", "id", "reference") if k in row]
    if not keys or not isinstance(keys[0], str) or not keys[0].strip() or any(k != keys[0] for k in keys):
        raise ValueError("Specify one unambiguous invoice reference.")
    return keys[0]


def _vendor(record):
    if "vendor" not in record:
        return None
    name = record["vendor"]
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Supply a nonempty vendor name.")
    return " ".join(name.split()).casefold()


def solve(**params):
    """Discrepancy is the signed invoice total minus matched postings, or PO total."""
    if "query" in params and not params.get("invoice"):
        query = params["query"]
        if not isinstance(query, str):
            raise ValueError("Expected a reconciliation request.")
        query = re.sub(r"^(?:reconcile|three-way match)\s+", "", query.strip(), flags=re.I)
        parts = re.split(r"\s+against\s+(?:ledger:?\s+)?", query, maxsplit=1, flags=re.I)
        if len(parts) != 2:
            raise ValueError("Include the invoice and its ledger or PO and receipt.")
        params = {"invoice": parts[0], "ledger": parts[1]}
    invoice, ledger = _decode(params.get("invoice")), _decode(params.get("ledger"), True)
    # "number" in an invoice identifies the bill. A ledger number on its
    # own could identify a journal entry, so it cannot establish a match.
    if isinstance(invoice, dict):
        aliases = {"number":"invoice_number", "invoice_no":"invoice_number",
                   "invoice_ref":"reference", "supplier":"vendor", "total_due":"total"}
        invoice = _unique_object([(aliases.get(k, k), v) for k, v in invoice.items()])
    if isinstance(ledger, dict) and "postings" in ledger:
        ledger = _unique_object([("entries" if k == "postings" else k, v) for k, v in ledger.items()])
    # A single signed journal row follows the same checks as a list of postings.
    if (isinstance(ledger, dict) and {"amount", "total"} & ledger.keys()
            and ledger.keys() <= {"invoice", "invoice_number", "invoice_id", "id", "reference", "currency", "amount", "total", "status",
                                  "entry_id", "account", "vendor", "customer", "date", "posted_at"}):
        ledger = [ledger]
    if isinstance(ledger, list):
        ledger = {"entries": ledger}
    if not isinstance(invoice, dict) or not isinstance(ledger, dict):
        raise ValueError("Supply both invoice and ledger records.")
    ref = _reference(invoice)
    currency = invoice.get("currency")
    if not isinstance(currency, str) or not re.fullmatch("[A-Z]{3}", currency):
        raise ValueError("Specify the invoice ID and currency code.")
    total = _amount(invoice)
    evidence = [invoice]
    errors, sources = [], []
    if "po" in ledger or "receipt" in ledger:
        po, expected = _check_order(invoice, ledger, errors)
        evidence.extend((ledger["po"], ledger["receipt"]))
        sources.append(f"{po} {expected}")
        if total != expected:
            errors.append(f"invoice minus PO {total - expected}")
    elif "lines" in invoice:
        if set(invoice) - {"invoice_number", "invoice_id", "id", "reference", "currency", "amount", "total", "lines", "tax",
                           "vendor", "status", "date", "invoice_date", "due_date", "po_number"}:
            raise ValueError("Supply net prices and document tax only for an itemized invoice.")
        _check_total("invoice", invoice, _items(invoice), errors)
    if "entries" in ledger:
        entries = ledger["entries"]
        if not isinstance(entries, list):
            raise ValueError("Ledger entries must be a list.")
        postings, amounts, seen = [], [], set()
        unposted = 0
        for row in entries:
            if not isinstance(row, dict):
                raise ValueError("Each posting needs an invoice reference.")
            aliases = {"invoice":"invoice_number", "invoice_ref":"reference", "invoice_no":"invoice_number",
                       "supplier":"vendor", "posted_amount":"amount"}
            row = _unique_object([(aliases.get(k, k), v) for k, v in row.items()])
            if _reference(row) != ref:
                continue
            for field in ("currency", "vendor"):
                if field in ledger and field in row and ledger[field] != row[field]:
                    raise ValueError("Ledger header and posting disagree.")
            row = {**{k:ledger[k] for k in ("currency","vendor") if k in ledger}, **row}
            if row.get("customer") and invoice.get("customer"):
                if not all(isinstance(r["customer"], str) for r in (row,invoice)) or row["customer"].casefold() != invoice["customer"].casefold():
                    raise ValueError("Customer names do not agree.")
            status = row.get("status", "posted")
            if not isinstance(status, str):
                raise ValueError("Posting status must be explicit text.")
            status = status.strip().casefold()
            if status in {"pending", "draft"}:
                unposted += 1
                continue
            if status != "posted":
                raise ValueError("Supply posted entries in the invoice currency.")
            postings.append(row)
        # A reference can be local to each supplier. Resolve collisions before summing.
        suppliers = {_vendor(row) for row in postings}
        if len(suppliers - {None}) > 1:
            supplier = _vendor(invoice)
            if None in suppliers or supplier not in suppliers:
                raise ValueError("Specify the vendor for this shared invoice number.")
            postings = [row for row in postings if _vendor(row) == supplier]
        for row in postings:
            # Only a purchases account establishes that a debit increases billed costs.
            if ("debit" in row and not {"amount", "total", "credit"} & row.keys()
                    and re.search(r"\bpurchases(?: account| ledger)?$", str(ledger.get("account","")), re.I)):
                row["amount"] = _number(row.pop("debit"))
            if set(row) & {"debit", "credit", "direction", "debit_credit", "side"}:
                raise ValueError("Provide signed ledger amounts without debit or credit conventions.")
            if row.get("currency") != currency:
                raise ValueError("Supply posted entries in the invoice currency.")
            if "entry_id" in row:
                key = row["entry_id"]
                if not isinstance(key, str) or not key.strip() or key in seen:
                    raise ValueError("Duplicate or missing posting ID.")
                seen.add(key)
            amounts.append(_amount(row, signed=True))
            evidence.append(row)
        if not amounts:
            raise ValueError("No ledger posting references this invoice.")
        expected = sum(amounts)
        summary = f"{len(amounts)} posting{'s' if len(amounts) != 1 else ''} net {expected}"
        if 1 < len(amounts) <= 5:
            summary += " (" + " ".join(f"{value:+}" for value in amounts) + ")"
        if unposted:
            summary += f" ({unposted} pending or draft excluded)"
        if "lines" in invoice and "po" not in ledger:
            summary += " after checking invoice lines and tax"
            posted = evidence[1:]
            if all(isinstance(r.get("account"), str) for r in posted):
                billed = _items(invoice)
                by_account = {}
                for r, amount in zip(posted,amounts):
                    account = r["account"]
                    by_account[account] = by_account.get(account,0) + amount
                if billed.keys() == by_account.keys():
                    for item, (qty, price) in billed.items():
                        if qty * price != by_account[item]:
                            errors.append(f"{item} billed {qty*price} but posted {by_account[item]}")
        sources.append(summary)
        if total != expected:
            errors.append(f"invoice minus ledger {total - expected}")
    if not sources:
        raise ValueError("Supply ledger postings or an order with a receipt.")
    vendors = set()
    for record in evidence:
        if vendor := _vendor(record):
            vendors.add(vendor)
        if "status" in record:
            status = record["status"]
            if not isinstance(status, str) or not status.strip():
                raise ValueError("Supply a nonempty document status.")
            status = status.strip().casefold()
            if status in {"draft", "cancelled", "canceled", "void", "voided", "reversed", "rejected"}:
                raise ValueError("A cancelled or invalidated document cannot support reconciliation.")
            if record is ledger.get("receipt") and status not in {
                "received", "fully received", "posted", "accepted", "confirmed", "completed", "delivered"
            }:
                raise ValueError("The goods receipt status does not confirm receipt.")
    if len(vendors) > 1:
        if "vendor" not in invoice and "entries" in ledger:
            raise ValueError("Specify the vendor for this shared invoice number.")
        errors.append("vendor mismatch across the supplied records")
    delta = total - expected
    if abs(delta) > 10**12 or Decimal(str(float(delta))) != delta:
        raise ValueError("Discrepancy cannot be represented exactly.")
    explanation = f"{ref} {currency} {total} compared with " + " and ".join(sources) + "."
    if errors:
        explanation += " " + "; ".join(errors) + "."
    return dict(reconciled=not errors, discrepancy=float(delta), explanation=explanation)
