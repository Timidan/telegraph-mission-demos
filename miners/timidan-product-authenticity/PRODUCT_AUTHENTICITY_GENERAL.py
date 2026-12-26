"""Screen an Apple-branded Lightning to USB-A cable using reported physical features.

The comparison follows https://support.apple.com/en-us/111103. Require at
least two distinct signs at each end and agreement across every observation.
The result describes visual consistency. It cannot establish chain of custody.
"""
import re

_SOURCE = "https://support.apple.com/en-us/111103"
_FORMAT = ("Use e.g. Apple Lightning to USB-A cable; Lightning: one piece, gray insert; "
           "USB-A: gold contacts, flat shell. Supply at least two observations per end.")
# Positive and negative examples for the same physical feature count only once.
_SIGNS = {
    "Lightning": (
        (r"(?:one|single) piece", r"multi piece|(?:multiple|two) pieces"),
        (r"smooth(?: finish)?", r"(?:rough|uneven|inconsistent)(?: finish)?"),
        (r"rounded (?:smooth )?(?:(?:silver|gold) )?contacts", r"squared? (?:uneven )?contacts"),
        (r"(?:gr[ae]y|metallic) (?:faceplate )?insert", r"(?:black|white) (?:faceplate )?insert"),
        (r"(?:boot )?7[.]7 ?mm ?[x×] ?12 ?mm(?: boot)?", r"(?:uneven|varying) boot width"),
    ),
    "USB-A": (
        (r"trapezoidal interlocks", r"(?:right angled?|rectangular|square) interlocks"),
        (r"(?:evenly|equally) spaced interlocks", r"(?:unevenly|inconsistently) spaced interlocks"),
        (r"gold(?: plated)? contacts", r"silver(?: plated)? contacts"),
        (r"(?:smooth|flat|smooth flat) shell", r"(?:rough|grainy) shell|shell (?:divot|detent)"),
        (r"(?:uniform )?flat insulator", r"(?:notched|indented) insulator"),
    ),
}


def solve(product):
    """Compare a single structured inspection. Unknown or conflicting reports are refused."""
    if not isinstance(product, str) or len(product) > 256 or len(product.encode()) > 256:
        raise ValueError(_FORMAT)
    text = " ".join(product.lower().replace("-", " ").split()).rstrip(".")
    parts = re.split(r"\s*[;|]\s*", text)
    if len(parts) != 3 or not re.fullmatch(
        r"apple(?: branded)? (?:lightning to usb(?: a)?|usb a to lightning) cable", parts[0]
    ):
        raise ValueError(_FORMAT)
    readings = {}
    directions = set()
    for part in parts[1:]:
        match = re.fullmatch(r"(lightning|usb(?: a)?)(?: end)?\s*:\s*(.+)", part)
        if not match:
            raise ValueError(_FORMAT)
        end = "Lightning" if match[1] == "lightning" else "USB-A"
        if end in readings:
            raise ValueError("Report each connector once. " + _FORMAT)
        features = {}
        for term in re.split(r"\s*,\s*| and ", match[2]):
            for index, (positive, negative) in enumerate(_SIGNS[end]):
                good = bool(re.fullmatch(positive, term))
                if good or re.fullmatch(negative, term):
                    if index in features:
                        raise ValueError("Report one observation per feature.")
                    features[index] = term
                    directions.add(good)
                    break
            else:
                raise ValueError("Unrecognized observation. " + _FORMAT)
        if len(features) < 2:
            raise ValueError(_FORMAT)
        readings[end] = ", ".join(features.values())
    if len(directions) != 1:
        raise ValueError("The reported signs conflict. The cable needs further inspection.")
    positive = directions.pop()
    return {
        "product": "Apple-branded Lightning to USB-A cable",
        "verdict": "Likely authentic" if positive else "Likely counterfeit",
        "authentic": positive,
        "evidence": [
            "Lightning end: " + readings["Lightning"],
            "USB-A end: " + readings["USB-A"],
            "Reported features agree with Apple's " + (
                "original examples." if positive else "counterfeit or uncertified examples."),
            "Visual comparison only. It cannot certify a particular unit.",
            _SOURCE,
        ],
    }
