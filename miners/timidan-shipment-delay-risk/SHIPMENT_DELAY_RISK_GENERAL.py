"""Compute a conditional late fraction from supplied, completed transit observations."""
from datetime import datetime
from decimal import Decimal
import json
import re

EXAMPLE = {"shipment": json.dumps({
    "reference": "DEMO-L8", "lane": "West Pier to Northgate", "service": "Air consolidation",
    "checkpoint": "Customs inspection pending", "as_of": "2026-05-08T12:00Z", "due": "2026-05-09T12:00Z",
    "history": [{"id": "D-" + str(i), "lane": "West Pier to Northgate", "service": "Air consolidation",
                 "checkpoint": "Customs inspection pending", "completed": f"2026-04-{i:02d}T12:00Z",
                 "hours_remaining_at_checkpoint": hours}
                for i, hours in enumerate((21, 28, 20, 39, 24, 30, 37, 16), 1)]})}


def _time(text):
    if not isinstance(text, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d)?(?:Z|[+-]\d\d:[0-5]\d)", text):
        raise ValueError("Every time must have a UTC offset.")
    return datetime.fromisoformat(text)


def _object(items):
    if len(dict(items)) != len(items):
        raise ValueError("Duplicate fields in shipment evidence.")
    return dict(items)


def _assessment(doc, late, count, seconds):
    if count < 5:
        raise ValueError("Need five distinct completed observations matching lane, service and checkpoint.")
    level = ("low", "moderate", "high", "severe")[min(3, (late * 4) // count)]
    return dict(risk_level=level, delay_probability=round(late / count, 6),
                factors=[doc[k] for k in ("lane", "service", "checkpoint")], comparable_count=count, late_count=late,
                summary=f"{late} of {count} comparable checkpoint durations exceeded the {seconds/3600:.3f}-hour checkpoint budget. "
                        "This empirical late fraction uses the supplied history and risk bands starting at 0%, 25%, 50% and 75%.")


def _durations(values, size):
    tokens = re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", values.strip(), flags=re.I)
    if not all(re.fullmatch(r"\d{1,4}(?:\.\d{1,6})?", x) for x in tokens):
        raise ValueError("Supply a list of completed durations in hours.")
    if size:
        names = "five six seven eight nine ten eleven twelve".split()
        stated = int(size) if size.isdigit() else 5 + names.index(size.casefold())
        if stated != len(tokens):
            raise ValueError("The duration list and stated observation count disagree.")
    history = [Decimal(t) for t in tokens]
    if not all(0 < h <= 8760 for h in history):
        raise ValueError("Completed durations must be positive and within one year.")
    return history


_COUNT = r"\d{1,3}|five|six|seven|eight|nine|ten|eleven|twelve"


def _relative(text):
    """Same checkpoint, explicit time budget and completed comparable journeys."""
    clauses = re.split(r"[.;]\s+", text.rstrip(".?"))
    if len(clauses) == 3 and re.fullmatch(
            r"(?:assess|estimate|calculate|report) (?:the )?(?:delay )?(?:risk|probability|late fraction)"
            r"(?: (?:using|from) (?:the )?(?:observed|historical) late fraction)?", clauses[-1], re.I):
        clauses.pop()
    if len(clauses) != 2:
        raise ValueError("Supply one remaining budget and one completed transit series.")
    budget = re.fullmatch(
        r"(?:parcel|shipment|consignment) #?([\w-]+)(?: has |, | with |: )"
        r"(\d{1,4}(?:\.\d{1,6})?) (hours?|minutes?) (?:remaining|left)"
        r"(?: (?:until|before|to meet) (?:the )?(?:delivery )?deadline)?", clauses[0], re.I)
    # Isolate the measurement basis before parsing the numerical series. No implicit
    # conversion of end-to-end durations into times remaining from a later checkpoint.
    scope = re.compile(r"\bfrom (?:this|the same|the current) ([\w -]{1,60}?) to delivery\b", re.I)
    checkpoints = scope.findall(clauses[1])
    series = scope.sub("", clauses[1]).strip(" ,")
    match = re.fullmatch(
        rf"(?:the )?(?:last |previous )?(?:({_COUNT}) )?(?:comparable |completed )?"
        r"(?:parcels|shipments|deliveries|consignments) on (?:this|the same) (?:route|lane) and "
        r"(?:the same )?service (?:took|required) ([0-9., and]+?) hours?", series, re.I)
    if not budget or not match or len(checkpoints) != 1:
        raise ValueError("Match the lane, service and checkpoint of the completed observations.")
    seconds = Decimal(budget[2]) * (60 if budget[3].lower().startswith("minute") else 3600)
    if not 0 < seconds <= 8760 * 3600:
        raise ValueError("Invalid time remaining.")
    samples = _durations(match[2], match[1])
    doc = dict(lane="same lane as supplied", service="same service as supplied", checkpoint=checkpoints[0])
    late = sum(h * 3600 > seconds for h in samples)
    return dict(_assessment(doc, late, len(samples), seconds), reference=budget[1],
                basis="Supplied remaining budget and completed durations from the same checkpoint")


def _series(text):
    """Compare completed durations to a same-day checkpoint-to-due budget."""
    if len(text) > 1800:
        raise ValueError("Use a structured journal for long series.")
    text = " ".join(text.split())
    if re.search(r"\b(?:hours?|minutes?) (?:left|remaining)\b", text, re.I):
        return _relative(text)
    clock = r"(?:[01]\d|2[0-3]):[0-5]\d"
    words = r"[A-Za-z0-9][\w' -]{0,48}?"
    record = re.fullmatch(
        rf"(?:{words} )?(?:parcel|shipment|consignment) #?([\w-]+) from ({words}) to ({words})(?:, | via )({words})[.;] "
        rf"(?:reached |arrived at )(?:the )?({words}) at ({clock}),? due (?:by |at )?({clock})(?: today| the same day)[.;] "
        rf"(?:the )?(?:last |previous )?(?:({_COUNT}) )?"
        rf"({words}) (?:parcels|shipments|deliveries|consignments) (?:on|along) (?:this|the same) (?:route|lane) "
        r"(?:took|required) ([0-9., and]+?) hours from (?:the )?([\w -]+?) (?:arrival|check-in) to delivery[.;] "
        rf"(?:assess (?:the )?(?:delay )?risk|estimate (?:the )?risk|check|as of)(?: at)? ({clock})[.?]?",
        text, re.I)
    if not record:
        raise ValueError("Give the route, service, same-day checkpoint and deadline, completed transit hours and assessment time.")
    ref, origin, dest, service, stage, reached, due, size, group, values, basis, as_of = record.groups()
    if (not re.fullmatch(r".*\b" + re.escape(basis.casefold()), stage.casefold()) or
            service.casefold().removesuffix(" delivery") != group.casefold().removesuffix(" delivery")):
        raise ValueError("The historical service and checkpoint must match the shipment.")
    if as_of != reached or due <= reached:
        raise ValueError("A completed-duration series must be assessed at arrival, before the same-day deadline.")
    def minute(t):
        return int(t[:2]) * 60 + int(t[3:])
    budget = (minute(due) - minute(reached)) * 60
    history = _durations(values, size)
    doc = dict(lane=origin + " to " + dest, service=service, checkpoint=stage)
    late = sum(h * 3600 > budget for h in history)
    return dict(_assessment(doc, late, len(history), budget), reference=ref, as_of=as_of,
                basis="Same-day local clocks and the supplied completed series for this service at arrival")


def solve(*, shipment):
    if not isinstance(shipment, str):
        raise ValueError("Supply a shipment snapshot with comparable completed transit durations.")
    if not shipment.lstrip().startswith("{"):
        return _series(shipment)
    doc = json.loads(shipment, object_pairs_hook=_object, parse_float=Decimal)
    keys = ("lane", "service", "checkpoint")
    if not all(isinstance(doc.get(k), str) and doc[k].strip() for k in (*keys, "reference")):
        raise ValueError("Supply reference, directed lane, service and current checkpoint.")
    now = _time(doc.get("as_of"))
    seconds = (_time(doc.get("due")) - now).total_seconds()
    if seconds <= 0 or not isinstance(doc.get("history"), list):
        raise ValueError("Supply a future deadline and relevant history.")
    seen, late = set(), 0
    for item in doc["history"]:
        if not isinstance(item, dict) or not all(isinstance(item.get(k), str) and item[k].strip() for k in (*keys, "id")):
            raise ValueError("History requires an ID, lane, service and checkpoint per observation.")
        if any(item[k] != doc[k] for k in keys):
            continue
        if _time(item.get("completed")) > now:
            continue
        identity = item["id"].strip()
        if identity in seen or identity == doc["reference"].strip():
            raise ValueError("Repeated or self-referential transit sample.")
        hours = item.get("hours_remaining_at_checkpoint")
        if type(hours) not in (int, Decimal) or not 0 < hours <= 24 * 365:
            raise ValueError("Supply observed checkpoint-to-arrival durations in hours.")
        seen.add(identity)
        late += int(hours * 3600 > seconds)
    count = len(seen)
    return _assessment(doc, late, count, seconds)
