"""Explain polarity using English opinion terms and failure phrases in context."""
import re


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    if len(value) > 8192:
        raise ValueError("Use a single item up to 8192 characters.")
    return value.replace("\u2019", "'").strip()


def _sentences(text):
    # Keeps "1. Restarted it", "Dr. Vale" and "9 a.m. on Monday" together.
    parts = re.split(
        r"(?m)(?<=[.!?])(?<!^\d\.)(?<!^\d\d\.)(?<!\bDr\.)(?<!\bMr\.)(?<!\bMs\.)"
        r"(?:(?<![ap]\.m\.)|(?=\s+[A-Z]))\s+|\n+", text)
    return [p.strip() for p in parts if p.strip()]


def _clauses(text):
    out = []
    for s in _sentences(text):
        out += re.split(r"(?i);\s*|,?\s+\b(?:but|however)\b,?\s+", s)
    return [c.strip() for c in out if c.strip()]


# Format: ordinary English prose. Example: "The Larkspur guide is clear and helpful,
# but the index is not good."
# Score runs from -1 to 1. Marked sarcasm is rejected; unmarked sarcasm is not
# detected.
def solve(text):
    text = _text(text, "text").lower()
    if re.search(r"(?:^|\s)/s\b|\byeah,? right\b", text):
        raise ValueError("sarcasm is not supported")
    positive = set("good great excellent helpful clear love loved happy pleased "
                   "fantastic easy reliable impressive enjoyed amazing satisfied nice kind "
                   "friendly polite delighted brilliant perfect convenient smooth fast simple "
                   "efficient useful wonderful glad best beautiful awesome".split())
    negative = set("bad terrible awful poor confusing hate hated angry unhappy slow "
                   "broken useless disappointing disappointed frustrating "
                   "frustrated rude horrible worst painful difficult annoying annoyed unhelpful "
                   "expensive delayed unclear unreliable unpleasant dissatisfied "
                   "outraged stressful disaster unacceptable".split())
    neutral = set("okay ok average neutral adequate acceptable".split())
    negated = re.compile(r"(?:\b(?:not|never|no|hardly|cannot)|n't)\s+"
                         r"(?:(?!(?:only|just|believe|doubt)\b)\w+\s+){0,3}$")
    unreal = re.compile(
        r"\b(?:would|could|should|if|hope|wish)\b[^,]*$|\bused to be\b[^,]*$")
    strong = re.compile(r"\b(?:very|really|extremely|so|absolutely)\s+$")
    # Evaluate multi-word breakdowns before individual words. A question,
    # hypothetical failure or negated incident does not establish a complaint.
    failure = re.compile(
        r"\b(?:(?:fall(?:s|en|ing)?|fell|came|comes?|coming) apart"
        r"|(?:stopped|stops|quit|quits) (?:working|functioning|charging)"
        r"|(?:fell|falls?|fallen) short of (?:(?:my|our|the) )?expectations"
        r"|(?:let|lets) (?:me|us) down|(?:i|we) expected (?:more|better)(?=[.!]|$| from\b))\b")
    pos = neg = 0.0
    seen, plain = [], []
    # Contrast and independent predicates reset negation scope.
    clauses = re.sub(r"\b(?:and|yet|although|whereas)\b|[,;]", ";", text)
    words = positive | negative | neutral
    for clause in _clauses(clauses):
        if clause.endswith("?"):
            continue
        for phrase in failure.finditer(clause):
            before = clause[:phrase.start()]
            if not (negated.search(before) or unreal.search(before)):
                neg += 1.0
                seen.append(phrase.group())
        for m in re.finditer(r"[a-z]+", clause):
            word, before = m.group(), clause[:m.start()]
            if word not in words or unreal.search(before):
                continue
            flip = bool(negated.search(before))
            if word in neutral and not flip:
                plain.append(word)
                continue
            if flip:
                weight = 0.5 if word in negative else 1.0  # "not bad" is mild
            else:
                weight = 1.5 if strong.search(before) else 1.0
            if (word in negative) == flip:
                pos += weight
            else:
                neg += weight
            seen.append(("not " if flip else "") + word)
    def explain(terms):
        unique = list(dict.fromkeys(terms))
        return "Matched " + ", ".join(unique[:7]) + (" and more." if len(unique) > 7 else ".")

    if not seen:
        if plain:
            return {"sentiment": "Neutral", "score": 0.0,
                    "reason": explain(plain)}
        raise ValueError("no supported sentiment evidence in text")
    score = round((pos - neg) / max(pos + neg, len(seen)), 6)
    if pos and neg and abs(score) < 0.5:
        label = "mixed"
    else:
        label = "positive" if score > 0 else "negative"
    return {"sentiment": label.title(), "score": score,
            "reason": explain(seen)}
