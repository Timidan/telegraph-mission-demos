"""Compare reported changes or outcome counts. Pool only explicitly disjoint samples."""
import re
from fractions import Fraction
from decimal import Decimal, ROUND_HALF_UP

EXAMPLE = {"question": "Pool disjoint samples for first-pass yield:\n[West audit] 39/40\n[Central audit] 8/10\n[North audit] 55/60"}


def _rate(value):
    pct = Decimal(100*value.numerator) / Decimal(value.denominator)
    return str(pct.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) + "%"


_VALUE = r"\d{1,9}(?:\.\d{1,6})?"
_UNIT = r"(?:seconds?|minutes?|hours?|days?|percent|%)"
_CHANGE = re.compile(
    rf"(?:the )?([\w' -]{{1,60}}?)\s*(?::| reports?| shows?| records?| found| puts? it at)\s*"
    rf"(?:(?:an? )?(drop|fall|reduction|decrease|rise|gain|increase|change) )?(?:from )?"
    rf"({_VALUE})\s*({_UNIT})? (to|before,? and) ({_VALUE})\s*({_UNIT})( after)?", re.I)


def _changes(question, evidence):
    if not re.search(r"\b(?:chang\w*|reduc\w*|increas\w*|decreas\w*|shorten\w*|longer|faster|"
                     r"slower|improv\w*|fell|fall|rose|rise|compare|trend|difference|before)\b",question,re.I):
        raise ValueError("Ask about the observed change in one measure.")
    records={}
    units=set()
    for line in re.split(r"[;\n]+|(?<!\.)\.(?=\s|$)",evidence.strip()):
        if not line.strip():
            continue
        match=_CHANGE.fullmatch(" ".join(line.split()))
        if not match:
            raise ValueError("Each source needs an explicit before and after measurement.")
        source,word,before,u1,sep,after,u2,end=match.groups()
        if bool(end)!=sep.lower().startswith("before") or source.casefold() in records:
            raise ValueError("Supply distinct sources with complete paired observations.")
        units.update("%" if u.lower() in ("percent","%") else u.lower().rstrip("s") for u in (u1,u2) if u)
        change=Decimal(after)-Decimal(before)
        if word and word.lower()!="change":
            falling=word.lower() in ("drop","fall","reduction","decrease")
            if not change or falling!=(change<0):
                raise ValueError("The stated direction contradicts the reported values.")
        records[source.casefold()]=(source,before,after,change)
    if len(units)!=1 or not 2<=len(records)<=20:
        raise ValueError("Compare two to twenty distinct records in one common unit.")
    unit=units.pop()
    if unit=="%" and any(max(Decimal(a),Decimal(b))>100 for _,a,b,_ in records.values()):
        raise ValueError("Only percentages between 0 and 100 are supported.")
    delta_unit="percentage point" if unit=="%" else unit
    changes=[entry[3] for entry in records.values()]
    if len(set(changes))==1:
        diff=changes[0]
        label="a decrease" if diff<0 else "an increase"
        summary=f"{label} of {abs(diff)} {delta_unit}{'' if abs(diff)==1 else 's'}" if diff else "no change"
        group="Both" if len(changes)==2 else f"All {len(changes)}"
        brief=f"{group} sources report {summary}."
    elif min(changes)>0 or max(changes)<0:
        brief="All sources report "+("increases" if min(changes)>0 else "decreases")+" of different sizes."
    else:
        brief="The sources do not agree on the direction of change."
    def measure(x):
        return x+"%" if unit=="%" else f"{x} {unit}{'' if Decimal(x)==1 else 's'}"
    readings=[f"{source[0].upper()+source[1:]} lists {measure(a)} before and {measure(b)} after"
              for source,a,b,_ in records.values()]
    answer=brief+" "+". ".join(readings)+". These comparisons alone cannot establish a cause."
    return dict(answer=answer,source_count=len(records),sources=[v[0] for v in records.values()],brief=brief)


def solve(question=None):
    if not isinstance(question, str) or len(question)>12000:
        raise ValueError("Supply a metric and labeled source counts.")
    if "?" in question and re.search(r"\d+\s*"+_UNIT,question.split("?",1)[1],re.I):
        heading, evidence=question.split("?",1)
        return _changes(heading,evidence)
    lines = [s.strip() for s in question.splitlines() if s.strip()]
    if not 3 <= len(lines) <= 51:
        raise ValueError("Use a question followed by two to fifty source lines.")
    query = re.fullmatch(r"(pool (?:disjoint|non-overlapping) (?:samples|cohorts)|compare (?:rates|sources|results)) "
                         r"(?:for|on) ([^:?\n]{2,100})[:?]?", lines[0], re.I)
    if not query:
        raise ValueError("Use 'Compare rates for <metric>' or 'Pool disjoint samples for <metric>'.")
    pooled = query[1].lower().startswith("pool")
    counts, names = [], set()
    for line in lines[1:]:
        match = re.fullmatch(r"(?:\[([^\[\]]{1,120})\]|([^:]{1,120}):)\s*(\d{1,9})"
                             r"(?:\s*/\s*| (?:out of|of) )(\d{1,9})[.]?", line, re.I)
        if not match:
            raise ValueError("Supply source rows like '[July audit] 12/30'.")
        name = " ".join((match[1] or match[2]).split())
        yes,total = int(match[3]),int(match[4])
        if not name or name.casefold() in names or not 0 <= yes <= total or not total:
            raise ValueError("Each source needs a unique name and valid counts.")
        names.add(name.casefold())
        counts.append((name, yes, total, Fraction(yes,total)))
    low,high = min(x[3] for x in counts),max(x[3] for x in counts)
    brief = f"Across {len(counts)} sources, the observed rate ranges from {_rate(low)} to {_rate(high)}."
    if low == high:
        brief = f"All {len(counts)} sources report the same rate of {_rate(low)}."
    if pooled:
        yes,total = sum(x[1] for x in counts),sum(x[2] for x in counts)
        brief = f"Pooling the disjoint samples gives {yes}/{total} ({_rate(Fraction(yes,total))})."
    ordered = sorted(counts, key=lambda x:x[3], reverse=True)
    details = ", ".join(f"{name} {n}/{d} ({_rate(rate)})" for name,n,d,rate in ordered)
    difference = _rate(high-low).rstrip("%")
    answer = f"{query[2]}. {brief} The spread is {difference} percentage points. By source: {details}."
    if not pooled:
        answer += " The source groups are compared separately because overlap is unspecified."
    if len(brief)>80:
        raise ValueError("Requested summary is too long.")
    return dict(answer=answer, source_count=len(counts), sources=[x[0] for x in ordered], brief=brief)
