"""Read the latest supported outcome from a chronological English support ticket."""
import re
from datetime import datetime

_DAY = r"(?:mon|tues|wednes|thurs|fri|satur|sun)days?"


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


# Format: chronological text; optional ISO date prefixes and "Status:",
# "Resolution:" or "Step 1:" lines.
# Example: "The Larkspur printer was not working. I restarted the spooler (KB-104).
#           It is fixed now."
# Without a Resolution line, resolution is the last action recorded before the
# fix was confirmed; the ticket may not prove that it was the cause.
# Held: "Status: closed" is rejected because closed does not prove resolved.
def solve(ticket):
    text = _text(ticket, "ticket")
    stamp = (r"(?m)^[ \t]*\[?(\d{4}-\d\d-\d\d(?:[T ]\d\d:\d\d"
             r"(?::\d\d(?:\.\d+)?)?(?:Z|[+-]\d\d:\d\d)?)?)\]?[ \t]*[:-]?[ \t]*")
    try:
        moments = [datetime.fromisoformat(d) for d in re.findall(stamp, text)]
        if moments != sorted(moments):
            raise ValueError
    except (TypeError, ValueError):
        raise ValueError("Supply dates and times in chronological order using consistent time zones.") from None
    body = re.sub(stamp, "", text)
    role = r"(?:agent|customer|user|support|technician|client)"
    speaker = re.compile(rf"^[ \t]*({role})[ \t]*:[ \t]*", re.I)
    # Metadata lines may also be prefixed by the author of the update.
    body = re.sub(rf"(?im)^[ \t]*{role}[ \t]*:[ \t]*(?=(?:status|resolution)[ \t]*:)", "", body)
    if any(len(line) > 1024 for line in body.splitlines()):
        raise ValueError("Split the ticket into entries up to 1024 characters each.")

    declared = set()
    for value in re.findall(r"(?im)^[ \t]*status[ \t]*:(.*)$", body):
        value = value.strip(" \t.").lower()
        if value in {"resolved", "fixed", "solved"}:
            declared.add(True)
        elif value in {"open", "pending", "in progress", "on hold", "reopened",
                       "unresolved", "not resolved", "not fixed"}:
            declared.add(False)
        else:
            raise ValueError("Provide an explicit open or resolved status. Closure alone is ambiguous.")
    if len(declared) > 1:
        raise ValueError("Status lines contradict each other")
    notes = re.findall(r"(?im)^[ \t]*resolution[ \t]*:[ \t]*(\S.*)$", body)
    body = re.sub(r"(?im)^[ \t]*(?:status|resolution)[ \t]*:.*$", "", body)

    still_open = re.compile(
        r"\b(?:not|never|cannot|\w+n't)\s+(?:\w+\s+){0,2}"
        r"(?:resolved|fixed|solved|work|working|help|fix)\b"
        r"|\b(?:i |we )?(?:can't|cannot|unable to) (?:log in|sign in|open|print|access|connect|use|send|pay|receive|save)\b"
        r"|\b(?:still|keeps) (?:getting|seeing|showing) (?:an? |the )?(?:same )?(?:issue|problem|error)\b"
        r"|\b(?:remains? open|still unresolved|not yet resolved|issue persists|problem persists)\b"
        r"|\bno longer (?:works|working)\b|\bunresolved\b|\breopened\b"
        r"|\b(?:partly|partially|temporarily) (?:fixed|resolved|working)\b"
        r"|\b(?:broken|failing|happening|down) again\b"
        r"|\bstill (?:broken|failing|fails|happening|unable|can't|cannot|down)\b",
        re.I)
    initial_fault = re.compile(
        r"\b(?:was|were)(?:n't| not) (?:\w+ )?working\b|\bstopped working\b", re.I)
    done = re.compile(
        r"\b(?:resolved|fixed|solved)\b|\b(?:works|working) (?:now|again|fine)\b"
        r"|\bnow (?:works|working)\b|\b(?:is|are) working\b(?! on)", re.I)
    uncertain = re.compile(
        r"\b(?:will|would|should|might|may|if|until|once|please|needs?|want|hope|"
        r"to be|can you)\b|\?$", re.I)
    verbs = (r"(?:restarted|reset|cleared|reinstalled|installed|updated|replaced|"
             r"refunded|repaired|reconfigured|restored|reconnected|issued|applied|rebooted|"
             r"checked|changed|removed|enabled|disabled|contacted|tried)\b(?!\s*:)")
    step = re.compile(
        r"^(?:then )?(?:(?:i|we|support|(?:the )?agent)(?:'ve| have| has)? )?"
        rf"(?:then |also )?{verbs}|\b(?:was|were) {verbs}"
        r"|^step\s*\d*\s*:|^\d{1,2}[.)]\s", re.I)

    # Recurrence. Negated or modal forms ("has not returned", "may come back")
    # do not match, because only the listed words may precede the verb.
    fault = (r"(?:issue|problem|error|fault|bug|failure|symptom|outage|glitch|crash|"
             r"warning|jam|leak|freeze|lag|noise)(?:e?s)?")
    place = (r"(?: (?:with|on|in|from|for|of)(?: (?!(?:not|no|never|\w+n't|may|might|"
             r"could|would|should|if|and|or|when|after|that|who|is|are|was|were)\b)"
             r"[\w'-]+){1,4}?)?")
    lead = (r"(?:(?:has|have|had|is|are|was|were|then|later|soon|now|just|also|since|"
            r"(?!(?:hardly|barely|scarcely)\b)\w+ly) )*")
    back = (r"(?:c(?:ame|omes) back|return(?:ed|s)"
            r"|(?:(?<=has )|(?<=have )|(?<=had )|(?<=since )|(?<=now )|(?<=just )"
            r"|(?<='s ))come back"
            r"|(?:(?<=is )|(?<=are )|(?<=was )|(?<=were )|(?<=now )|(?<='s ))back"
            r"|(?:keeps?|kept|started|is|are) (?:coming back|returning))\b")
    repeat = (r"(?:(?:recur|re-?occur)(?:s|red)|re-?appear(?:s|ed)|resurfac(?:es|ed)"
              r"|(?:keeps?|kept|started|is|are) (?:recurring|re-?occurring|reappearing)"
              r"|(?:happen|occur|appear|show)(?:s|r?ed|ing) (?:up |once |yet )?again)\b")
    later = (r"(?:again|(?:the )?(?:very )?(?:next|following|same)|"
             r"(?:\w+ ){1,3}(?:minutes?|hours?|days?|weeks?|months?) later)\b")
    when = (rf"(?=$|[.,!)]| (?!(?:online|up|to|clean|working|normal)\b)(?:{later}|"
            r"(?:and|when|as soon as|since|within|today|yesterday|tonight|overnight|"
            r"later|last|this (?:morning|afternoon|evening|week))\b|"
            r"after (?:\w+ ){1,3}(?:minutes?|hours?|days?|weeks?|months?)\b|"
            rf"on (?:the|\d|{_DAY})|{_DAY}))")
    # Names a fault, so it counts after any recorded action or fix.
    named = re.compile(
        rf"\b{fault}(?:'s)?{place} {lead}(?:{repeat}|{back}"
        r"(?! (?:to|under|no|by|was|is|an?(?! (?:\w+ ){1,3}later))\b))"
        rf"|\b(?:it|this|that|they)(?:'s)? {lead}{repeat}"
        rf"|\bsame (?:\w+ )?{fault} (?:once |yet )?again\b"
        r"|\b(?:stopped working|failed|fails|broke|crashed|froze|jammed|went down) "
        r"(?:once |yet )?again\b"
        r"|\b(?:fix|workaround) (?:did not|didn't) (?:last|hold|stick)\b", re.I)
    # "It came back" may mean recovery, so it counts only after a recorded fix.
    unnamed = re.compile(
        rf"(?:\b(?:it|this|that|they)(?:'s)? {lead}|^(?:and )?{lead}){back}{when}"
        rf"|\b(?:was|were|been|got) (?:fixed|resolved|solved) (?:\w+ ){{0,2}}?"
        rf"(?:and|then) {lead}c(?:ame|omes) back\b{when}"
        rf"|(?<!had )\bstopped working {later}", re.I)
    dismissed = re.compile(
        r"\b(?:if|unless|whether|in case)\b[^,]*$"
        r"|(?:\b(?:no|not|none|never|neither|nor|without|prevent|avoid)\b|n't\b)"
        r"(?:(?!,|\b(?:and|so|because|before|after|when|since|until|then|as|now|why|"
        r"how)\b).)*$"
        r"|\b(?:unrelated|different|another|separate|other) "
        r"(?:(?!the\b)[\w'-]+ ){0,2}$", re.I)

    def recurred(clause, acted, fixed):
        s = " ".join(clause.split())
        if s.endswith("?"):
            return False
        found = list(named.finditer(s)) if acted or fixed or done.search(s) else []
        for m in unnamed.finditer(s):
            if fixed or done.search(s[:m.end()]):
                found.append(m)
        for m in found:
            before, after = s[:m.start()], s[m.end():]
            if dismissed.search(before):
                continue
            if (re.search(r"(?i)\b(?:when|whenever|once|until|next time)\b[^,]*$", before)
                    and re.search(r"(?i)\b(?:comes|returns|recurs|re-?occurs|"
                                  r"re-?appears|resurfaces|happens|occurs|appears|"
                                  r"shows|fails)\b", m.group())):
                continue  # advice such as "call us when the error returns"
            if (re.search(r"(?i)\b(?:had|kept)\b", m.group())
                    and re.search(r"(?i)\b(?:before|previously|until)\b", after)):
                continue  # history that ended before the recorded fix
            recovery = None if uncertain.search(s) else done.search(after)
            if recovery and not re.search(
                    r"(?i)\b(?:after|since|though|although|despite|when)\b"
                    r"(?:(?!,|\band\b).)*$", after[:recovery.start()]):
                continue  # "came back and is fixed now"
            return True
        return False

    state = action = fix = None
    steps = []
    def entries():
        for line in body.splitlines():
            label = speaker.match(line)
            actor = label[1].lower() if label else None
            for clause in _clauses(line[label.end():] if label else line):
                yield actor, clause

    for actor, c in entries():
        if step.search(c) and not uncertain.search(c):
            recorded = c
            if actor:
                name = "Support" if actor == "support" else "The " + actor
                if re.match(r"(?i)^(?:i|we) " + verbs, c):
                    recorded = re.sub(r"(?i)^(?:i|we) ", name + " ", c)
                elif re.match(verbs, c, re.I):
                    recorded = name + " " + c[0].lower() + c[1:]
            steps.append(recorded)
            if not re.search(r"\b(?:checked|contacted|tried)\b", c, re.I):
                action = recorded
        if still_open.search(c) and not c.endswith("?") and not re.search(r"(?i)\b(if|unless|whether)\b", c):
            if steps or not initial_fault.search(c):
                state, fix, action = False, None, None
        elif recurred(c, bool(steps), state is True):
            # The earlier action did not hold, so it cannot be a later resolution.
            state, fix, action = False, None, None
        elif done.search(c) and not uncertain.search(c):
            state = True
            fix = c if re.search(r"\bby \w+ing\b", c, re.I) else action
    if declared:
        label = declared.pop()
        if state is not None and state != label:
            raise ValueError("Status line contradicts the ticket narrative")
        if state is None:
            state, fix = label, action
    if state is None:
        raise ValueError("ticket does not state whether the issue is resolved")
    if notes and re.fullmatch(r"(?i)(?:none|n/?a|tbd|pending|unknown)\.?",
                              notes[-1].strip()):
        notes = []
    resolution = (notes[-1].strip() if notes else fix) if state else None
    if state and not resolution:
        raise ValueError("ticket is marked resolved but records no resolution")
    refs = [m.group().rstrip(".,;:") for m in re.finditer(
        r"\bKB[- ]?\d+\b|https?://[a-zA-Z0-9.-]+(?:/[^\s<>\"'?#)]*)?", text)]
    if state:
        brief = "The customer ticket was resolved."
        step_text = resolution.strip().rstrip(".!")
        step_text = re.sub(r"(?i)\s*\(?KB[- ]?\d+\)?$", "", step_text)
        if (re.fullmatch(r"[a-zA-Z][A-Za-z '\-]{1,49}", step_text)
                and re.match(rf"(?i)(?:i|we|the {role}|support) " + verbs, step_text)):
            step_text = re.sub(r"(?i)^(?:i|we) ", "the reporter ", step_text)
            brief = "It worked after " + step_text[0].lower() + step_text[1:] + "."
            if len(brief) > 80:
                brief = "The customer ticket was resolved."
    elif steps:
        brief = "The issue remains open after the recorded steps."
    else:
        brief = "The issue remains open."
    result = {"resolved": state, "steps": steps, "sources": list(dict.fromkeys(refs)), "brief": brief}
    if resolution:
        result["resolution"] = resolution
    return result
