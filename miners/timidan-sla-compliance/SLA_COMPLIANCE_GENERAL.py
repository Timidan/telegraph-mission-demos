"""Compute time-based service availability from supplied downtime records."""
import calendar
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import re

EXAMPLE = {"service": "Checkout API, SLA 99.95%",
           "period": "2026-11 UTC; down 2026-11-03T09:00Z to 2026-11-03T09:18Z; "
                     "down 2026-11-03T09:12Z to 2026-11-03T09:30Z; exclude 2026-11-03T09:10Z to 2026-11-03T09:15Z"}


def _timestamp(value):
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None or t.microsecond:
        raise ValueError("Use timestamps to whole seconds including UTC offsets.")
    return t.astimezone(timezone.utc)


def _window(label):
    if match := re.fullmatch(r"(?:last |past )?([1-9]\d{0,3}) (day|hour)s?", label, re.I):
        seconds = int(match[1]) * (86400 if match[2].lower() == "day" else 3600)
        return None, None, seconds
    if match := re.fullmatch(r"(\S+) (?:to|through) (\S+)", label, re.I):
        start, end = map(_timestamp, match.groups())
    else:
        month = label.upper().removesuffix(" UTC")
        pattern = "%Y-%m" if month[0].isdigit() else ("%b %Y" if len(month.split()[0]) == 3 else "%B %Y")
        start = datetime.strptime(month, pattern).replace(tzinfo=timezone.utc)
        end = start + timedelta(days=calendar.monthrange(start.year, start.month)[1])
    if not start < end <= datetime.now(timezone.utc):
        raise ValueError("Use a completed interval.")
    return start, end, int((end-start).total_seconds())


def _span(intervals):
    total, edge = 0, None
    for a, b in sorted(intervals):
        if edge is None or b > edge:
            total += int((b - (max(a, edge) if edge else a)).total_seconds())
            edge = b
    return total


def _measure(window, records):
    start, end, total = _window(window)
    if len(records) == 1:
        rec = re.fullmatch(r"(?:(?:total )?downtime\s*[:=]?\s*(\d{1,10}(?:\.\d{1,6})?)\s*([a-z]+)"
                           r"|(\d{1,10}(?:\.\d{1,6})?)\s*([a-z]+) (?:of )?(?:total )?downtime)", records[0], re.I)
        if rec:
            amount, unit = rec.groups()[:2] if rec[1] else rec.groups()[2:]
            scale = {"s": 1, "sec": 1, "second": 1, "m": 60, "min": 60, "minute": 60,
                     "h": 3600, "hr": 3600, "hour": 3600}.get(unit.lower().removesuffix("s") if len(unit) > 1 else unit.lower())
            if scale:
                return total, Decimal(amount) * scale
    if start is None:
        raise ValueError("Supply total downtime for a relative period.")
    outages, exclusions = [], []
    for record in records:
        short = re.fullmatch(r"(?:only |sole )?(outage|down|downtime|exclude|excluded maintenance)"
                             r"(?: was|:)?(?: on| from)? (\d{1,2}) ([a-z]+)(?: (\d{4}))?(?: from| at)?"
                             r" (\d\d?:\d\d) (?:to|until|-) (\d\d?:\d\d) UTC", record, re.I)
        if short:
            if not short[4] and start.year != (end - timedelta(seconds=1)).year:
                raise ValueError("Give the outage year for multi-year periods.")
            label = f"{short[2]} {short[3]} {short[4] or start.year}"
            day = datetime.strptime(label, "%d %b %Y" if len(short[3]) == 3 else "%d %B %Y").date()
            record = f"{short[1]} {day}T{short[5].zfill(5)}Z to {day}T{short[6].zfill(5)}Z"
        m = re.fullmatch(r"(down|outage|downtime|exclude|excluded maintenance)\s*:?\s+(\S+) (?:to|-) (\S+)", record, re.I)
        if not m:
            raise ValueError("Supply total downtime or explicit outage and exclusion intervals.")
        a, b = _timestamp(m[2]), _timestamp(m[3])
        if a >= b or a >= end or b <= start:
            raise ValueError("Unordered or unrelated time interval.")
        target = exclusions if m[1].lower().startswith("exclude") else outages
        target.append((max(start, a), min(end, b)))
    if not outages:
        raise ValueError("Explicit downtime evidence required, including for zero downtime.")
    excluded = _span(exclusions)
    return total - excluded, _span(outages + exclusions) - excluded


def solve(service=None, period=None, **extra):
    if extra or not all(isinstance(x, str) and x.strip() for x in (service, period)):
        raise ValueError("Supply the service, measurement period and downtime.")
    parts = re.split(r"\s*[,;\n]\s*|\.\s+", period.strip().rstrip("."))
    name, *evidence = re.split(r"\.\s+|[;\n]\s*(?!sla\b)", service.strip().rstrip("."), flags=re.I)
    parts.extend(evidence)
    notes = r"no (?:planned )?exclusions|(?:monitoring|measurements) covered the (?:full|entire) period"
    parts = [parts[0], *(p for p in parts[1:] if not re.fullmatch(notes, p, re.I))]
    if len(parts) < 2 or not all(parts):
        raise ValueError("Append measured outage duration or intervals to the period.")
    target = None
    m = re.fullmatch(r"(.+?)[ ,;:(]+(?:sla(?: target)?\s*[:=]?\s*(\d{1,3}(?:\.\d{1,6})?)%"
                     r"|(\d{1,3}(?:\.\d{1,6})?)%\s*(?:(?:uptime|availability) )?(?:sla|target))\)?", name, re.I)
    if m:
        name, target = m[1].strip(), Decimal(m[2] or m[3])
        if not 0 <= target <= 100:
            raise ValueError("Invalid SLA target.")
    if "%" in name or not name or ";" in name or "\n" in name:
        raise ValueError("Use a single explicit SLA percentage.")
    try:
        eligible, lost = _measure(parts[0], parts[1:])
    except OverflowError as exc:
        raise ValueError("Invalid date range.") from exc
    if eligible <= 0 or not 0 <= lost <= eligible:
        raise ValueError("Invalid downtime or no eligible service time.")
    percent = Decimal(100) * (eligible - lost) / eligible
    result = dict(service=name, period=parts[0], uptime_pct=float(round(percent, 6)))
    if target is not None:
        result.update(sla_target_pct=float(target), compliant=percent >= target)
    return result

