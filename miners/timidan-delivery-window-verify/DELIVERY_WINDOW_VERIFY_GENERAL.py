"""Read a supplied route quote, or count dates on its stated business calendar."""
from datetime import date, timedelta
import re

EXAMPLE = {"carrier": "Orchid Express",
           "route": "Ikeja to Ibadan; dispatched 2026-12-18; estimated delivery 2026-12-21 to 2026-12-23; Mon-Fri; holidays 2026-12-22"}
_DATE = r"(\d{4}-\d\d-\d\d)"
_KIND = r"(estimated|estimate|guaranteed|committed)"
_WINDOW = re.compile(r"(?<![\w.+-])(\d{1,3})(?:\s*(?:[-–—]|to)\s*(\d{1,3}))?\s+"
                     r"(?:business|working)[ -]days?\b", re.I)


def _window(quote, stops):
    """One business-day window or a forward/return pair on one explicit lane."""
    windows = list(_WINDOW.finditer(quote))
    if not 1 <= len(windows) <= 2 or re.search(
            r"\b(?:not|former|previous|formerly|old|expired|cancelled|except|up to|at least|"
            r"unavailable|no longer|additional|delay|plus|extra|calendar days?|handling|processing|more than|less than)\b", quote, re.I):
        raise ValueError("Supply a single current service window for this lane.")
    def match_lane(a, b):
        return re.search(r"(?<!\w)(?:from\s+)?" + re.escape(a) + r"(?:\s+to\s+|\s*(?:->|→)\s*)" +
                         re.escape(b) + r"(?=$|[,.;:]|\s+(?:and|is|takes|in|estimated|guaranteed))", quote, re.I)
    direct, inverse = match_lane(*stops), match_lane(*reversed(stops))
    lane = direct or inverse
    rest = quote[:lane.start()] + quote[lane.end():] if lane else quote
    rest = _WINDOW.sub("", rest)
    if re.search(r"\b(?:from|to|via|between|towards?)\b|->|→|\d+\s*(?:days?|hours?)\b", rest, re.I) or (
            not lane and re.search(r"\bfor\s+\w", rest, re.I)):
        raise ValueError("Unmatched lane or additional transit period.")
    back = re.search(r"\b(?:reverse|return(?:ing)?|back)\b", quote, re.I)
    if len(windows) == 2:
        if not lane or not back or lane.end() > windows[1].start() or back.start() < windows[0].end():
            raise ValueError("Two quotes require an explicit lane and return direction.")
        idx = 1 if inverse else 0
        context = quote[windows[0].end():] if idx else quote[:windows[1].start()]
    else:
        if inverse or back:
            raise ValueError("The quote is for the opposite direction.")
        idx, context = 0, quote
    kinds = re.findall(r"\b" + _KIND + r"\b", context, re.I)
    if len(kinds) > 1:
        raise ValueError("Ambiguous quote type.")
    low, high = windows[idx].groups()
    return int(low), int(high or low), kinds[0] if kinds else None


def _dated(terms):
    if len(terms) not in (3, 4) or terms[2].lower() not in ("mon-fri", "monday-friday"):
        raise ValueError("For dated quotes include dispatch, arrival and a Mon-Fri calendar.")
    dispatch = re.fullmatch(r"(?:dispatch(?:ed)?|shipped) " + _DATE, terms[0], re.I)
    arrival = re.fullmatch(_KIND + r" (?:delivery|arrival) " + _DATE + r"(?: to " + _DATE + r")?", terms[1], re.I)
    if not dispatch or not arrival:
        raise ValueError("Use an explicit dispatch date and an estimated or committed arrival.")
    excluded = set()
    if len(terms) == 4:
        if not terms[3].lower().startswith("holidays "):
            raise ValueError("Supply excluded dates after holidays.")
        excluded = {date.fromisoformat(x.strip()) for x in terms[3][9:].split(",")}
    start = date.fromisoformat(dispatch[1])
    first, last = date.fromisoformat(arrival[2]), date.fromisoformat(arrival[3] or arrival[2])

    def workday(day):
        return day.weekday() < 5 and day not in excluded

    if not start <= first <= last or (last-start).days > 730 or not workday(first) or not workday(last):
        raise ValueError("Invalid date order or delivery outside the stated business calendar.")
    def elapsed(day):
        return sum(workday(start + timedelta(days=n)) for n in range(1, (day-start).days + 1))
    return elapsed(first), elapsed(last), arrival[1]


def solve(carrier=None, route=None, **extra):
    if extra or not all(isinstance(x, str) and x.strip() for x in (carrier, route)):
        raise ValueError("Supply a named service and a route quote.")
    split = re.compile(r"\s*(?:;|\n|[:.]\s+|,\s+(?=estimated|guaranteed|committed|dispatch|shipped|\d))\s*", re.I)
    service, *service_terms = split.split(carrier.strip().rstrip("."), maxsplit=1)
    lane, *terms = split.split(route.strip().rstrip("."), maxsplit=1)
    if service_terms and terms:
        raise ValueError("Provide just one set of terms.")
    stops = re.split(r"\s*(?:->|→)\s*|\s+to\s+", lane, flags=re.I)
    if (not service or not (terms or service_terms) or len(stops) != 2 or not all(stops)
            or stops[0].casefold() == stops[1].casefold()):
        raise ValueError("Supply a named service, origin to destination and its business-day quote.")
    quote = (terms or service_terms)[0]
    if _WINDOW.search(quote):
        low, high, kind = _window(quote, stops)
    else:
        low, high, kind = _dated(re.split(r"\s*[;\n]\s*|,\s+(?=estimated|guaranteed|committed)", quote, flags=re.I))
    if not 0 <= low <= high <= 365:
        raise ValueError("Invalid transit-day bounds.")
    result = dict(carrier=service, route=lane, transit_days_min=low, transit_days_max=high)
    if kind:
        result["is_estimate"] = kind.lower().startswith("estimate")
    return result

