"""Resolve a parcel's last supported carrier scan from the supplied history."""
from datetime import datetime, timezone
import re

EXAMPLE = {"tracking_number": "LP-71248",
           "carrier": "Linden Post. Tracking LP-71248\n"
                      "2026-04-04T13:18Z | Picked up by recipient | Harbor Point\n"
                      "2026-04-04T14:01+01:00 | Ready for pickup | Harbor Point"}
_TIMESTAMP = r"(\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d)?(?:Z| UTC|[+-]\d\d:[0-5]\d))"
_DELIVERED = {"delivered","delivered to recipient","signed for by recipient","collected by recipient",
              "picked up by recipient","delivered to addressee","proof of delivery confirmed"}
_OPEN = {"label created","pre-transit","accepted","picked up by carrier","in transit","arrived at facility",
         "departed facility","at depot","out for delivery","delivery attempted","attempted delivery",
         "delivery failed","delivery exception","delayed","held at customs","customs clearance",
         "available for pickup","ready for collection","ready for pickup","delivered to pickup point",
         "awaiting collection","deposited in locker","return to sender","returned to sender",
         "delivery scan reversed","delivery scan corrected to in transit"}


# A day without a time or zone is a date. Never invent a scan timestamp.
_COLLECT = r"(?:(?:parcel )?locker|(?:pickup|pick-up|collection) (?:point|site|location|counter|locker)|post office)"
_TRANSIT = {"accepted by carrier", "package accepted", "shipped", "dispatched", "in transit to destination",
            "processing", "processing at facility", "handover to carrier", "handed to carrier",
            "received by carrier", "shipment received", "arrived", "departed", "sorted", "processed"}
_WAITING = {"pending", "delivery pending", "pending delivery", "awaiting delivery", "pending pickup",
            "awaiting pickup", "available for collection", "waiting for collection", "awaiting recipient pickup",
            "not delivered", "not yet delivered", "not delivered yet", "undelivered", "no delivery",
            "failed delivery", "delivery attempt failed", "failed delivery attempt", "delivery unsuccessful",
            "unsuccessful delivery attempt", "attempted delivery failed", "delivery attempt unsuccessful",
            "delivery postponed", "delivery rescheduled", "refused by recipient", "recipient refused",
            "recipient absent", "recipient unavailable", "address unknown", "held for pickup",
            "delivery refused", "held in customs", "customs hold", "customs cleared", "cleared customs",
            "awaiting customs clearance", "in customs", "held at depot", "delivery on hold", "on hold"}
_RETURN = {"returned", "returned to sender", "returned to shipper", "return to sender",
           "returned to origin", "returning to sender", "return in transit", "return initiated"}


def _event(state):
    if state in _DELIVERED or state in {"received by recipient",
            "received by addressee", "handed to recipient", "recipient signed", "recipient collected",
            "recipient picked up", "signed for", "signed by recipient", "signed by addressee",
            "delivered and signed for", "delivered and signed", "delivered (signed)", "delivered, signed",
            "delivered - signed", "delivered, signed for", "delivered to the recipient", "handed to the recipient",
            "delivered to consignee", "signed by consignee", "delivered to customer", "signed for by addressee"}:
        return "delivered"
    if state in _OPEN | _WAITING | _TRANSIT | _RETURN or state=="collected":
        return state
    if re.fullmatch(r"(?:delivered (?:to|at)|arrived at|arrival at|deposited (?:in|at)|left at|held at) (?:a |the )?" + _COLLECT, state):
        return "awaiting collection"
    if re.fullmatch(r"(?:ready|available) for (?:pickup|collection) at (?:the )?" + _COLLECT, state):
        return "awaiting collection"
    if re.fullmatch(r"(?:arrived|departed|processed|dispatched|received|sorted) (?:at |from )?"
                    r"(?:(?:regional|sorting|local|origin|destination) )?"
                    r"(?:hub|depot|facility|center|centre|warehouse|customs|office|terminal)(?: [a-z0-9]{1,3})?",state):
        return "in transit"
    if re.fullmatch(r"held (?:at|in) customs (?:awaiting|pending|for) (?:[a-z-]+ ){0,2}"
                    r"(?:documentation|documents|invoice|copy|clearance|inspection|paperwork|payment|information|fees|review|verification|checks|release|form|approval|details)",state):
        return "held at customs"
    if re.fullmatch(r"(?:attempted delivery|delivery attempted|delivery failed|failed delivery|"
                    r"delivery attempt failed|not delivered)(?:, |: | - | due to )"
                    r"(?:recipient (?:absent|unavailable|not home)|no answer|no one home|address (?:unknown|incomplete)|"
                    r"business closed|access denied|delivery refused|returned to sender|will retry)",state):
        return "delivery failed"
    signed = re.fullmatch(r"(?:delivered(?: to (?:the )?(?:recipient|addressee))?(?:, | - | and | ))?"
                          r"signed (?:for )?by (?:the )?([a-z][a-z.'-]*(?: [a-z][a-z.'-]*){0,2})",state)
    if signed and len(signed[1])<=50 and not re.search(
        r"\b(?:not|failed|refused|unknown|wrong|disputed|pending|unconfirmed|cancelled|except|neighbor|neighbour|"
        r"reversed|driver|sender|carrier|clerk|locker|agent|courier|office|returned|front|reception|staff|"
        r"concierge|guard|collection|pickup|unavailable|nobody|unverified|no|none|but|void|error)\b",signed[1]):
        return "delivered"
    raise ValueError("Unknown or qualified scan.")


def _dated(text):
    day = r"\d{4}-\d\d-\d\d"
    if len(text)>2600:
        raise ValueError("Use a short dated tracking summary.")
    m = re.fullmatch(rf"(?:package|parcel|shipment) status (?:on|as of) ({day}):\s*"
                     r"(?:tracking )?(?:scans|events|history):\s*(.+?)[.?!]?\s+"
                     r"(?:what is the (?:latest|current) status|has (?:the |this )?(?:package|shipment|parcel) "
                     r"been delivered|is (?:it|the package) delivered)\??", text, re.I|re.S)
    if not m:
        raise ValueError("Supply one dated package history and a status question.")
    asof = datetime.fromisoformat(m[1]).date()
    if asof>datetime.now(timezone.utc).date():
        raise ValueError("A future snapshot is not a carrier report.")
    rows = {}
    for line in re.split(r"\s*[;\n]\s*",m[2]):
        hit = re.fullmatch(rf"({day})(?:\s*[-:|]\s*|\s+)(.+)",line)
        if not hit:
            raise ValueError("Every scan requires a full day.")
        when = datetime.fromisoformat(hit[1]).date()
        if when>asof or when in rows:
            raise ValueError("Require one unambiguous event per day through the snapshot.")
        rows[when] = " ".join(hit[2].casefold().split()).rstrip(".")
    last = max(rows)
    for when,state in rows.items():
        # A named stop can precede a later scan. Never infer handoff from a facility name.
        if (when < last and re.fullmatch(r"(?:arrived|departed) (?:at |from )?(?:hub|depot) [a-z0-9][a-z0-9-]{3,23}",state)
                and not re.search(r"deliver|return|fail|cancel|wrong|reject|disput|sign|recipient|refus|revers",state)):
            rows[when] = "in transit"
        else:
            rows[when] = _event(state)
    if any(d!=last and s in {"delivered","returned","returned to sender","returned to shipper","returned to origin"}
           for d,s in rows.items()):
        raise ValueError("Events after a completed handoff need a timestamped history.")
    status = rows[last]
    if status=="collected":
        raise ValueError("Distinguish carrier and recipient collection.")
    return dict(status=status,delivered=status=="delivered")


def solve(*, tracking_number, carrier):
    if not all(isinstance(x,str) and x.strip() for x in (carrier,tracking_number)):
        raise ValueError("Include a tracking reference and a carrier scan history.")
    if tracking_number.strip() == carrier.strip():
        return _dated(carrier.strip())
    def sections_of(value):
        return re.split(r"\s*[;\n]\s*|\.\s+(?=tracking\b|parcel\b|shipment\b|\d{4}-\d\d-\d\d)",value.strip().rstrip("."),flags=re.I)
    name, *history = sections_of(carrier)
    key, *scans = sections_of(tracking_number)
    if scans and history:
        raise ValueError("Supply a single scan history.")
    sections = history or scans
    name,key = name.rstrip(":"),key.rstrip(":")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{2,48}",key) or not name or not sections:
        raise ValueError("A tracking number alone is insufficient. Include dated carrier scans.")
    scope = re.fullmatch(r"(?:tracking(?: number)?|parcel|shipment)\s*[:#]?\s*([\w-]+):?", sections[0], re.I)
    if scope:
        if scope[1] != key:
            raise ValueError("Tracking reference mismatch.")
        sections.pop(0)
    events = {}
    for line in sections:
        scan = re.fullmatch(_TIMESTAMP+r"(?:\s*[,|]\s*|\s*[-–:]\s+|\s+)(.+)",line,re.I)
        if not scan:
            raise ValueError("Require a complete, offset-dated event history.")
        when = datetime.fromisoformat(scan[1].upper().replace(" UTC","Z").replace("Z","+00:00"))
        if when > datetime.now(timezone.utc):
            raise ValueError("Future estimates are not scans.")
        text = " ".join(scan[2].split())
        # Parse an event plus a separately delimited location. Preserve explicit
        # arrival at a collection point as an open scan until recipient handoff.
        fields = re.split(r"\s*[|@]\s*",text,maxsplit=1)
        location = fields[1] if len(fields)==2 else ""
        main = fields[0].casefold()
        try:
            state = _event(main)
        except ValueError:
            match = re.fullmatch(r"(.+?)(?:,\s*| at )(.+)",main)
            if not match or location or re.match(r"signed\b",match[2]):
                raise
            state = _event(match[1])
            location = text[match.start(2):]
        if state=="collected":
            raise ValueError("Identify who collected the parcel.")
        if state=="delivered" and re.fullmatch(r"(?:the )?" + _COLLECT,location,re.I):
            state = "awaiting collection"
        if location and re.search(r"\b(?:not|wrong|reversed|cancelled|void|correction|error|pending|disputed|failed|undelivered|return(?:ed|ing)?|denied|refused|never|signed)\b",location,re.I):
            raise ValueError("Unresolved carrier qualification.")
        if when in events and events[when] != (state,location):
            raise ValueError("Conflicting scans at the same instant.")
        events[when] = (state,location)
    if not events:
        raise ValueError("No scans supplied.")
    delivered = False
    for stamp,(state,location) in sorted(events.items()):
        if delivered and state not in _DELIVERED and state not in {"delivery scan reversed","delivery scan corrected to in transit"}:
            raise ValueError("Unresolved conflict after delivery. Include a carrier correction.")
        delivered = state in _DELIVERED
    result = dict(carrier=name,tracking_number=key,status=state,delivered=delivered,
                  last_update=stamp.astimezone(timezone.utc).isoformat(),basis="Recipient handoff per supplied scans")
    if location:
        result["last_location"] = location
    return result
