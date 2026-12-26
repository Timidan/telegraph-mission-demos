"""Grade model answers against supplied evidence or fully checkable instructions.

Each [label] introduces one factual statement. The evaluator permits limited
normalization and checks the source attached to each claim. Short answer keys,
arithmetic and explicit output constraints are independent supported modes.
"""
import ast
import csv
import io
import json
import operator
import re
from decimal import Decimal, InvalidOperation
from fractions import Fraction

# Reported annual deliveries, independently sourced for each year.
# https://ir.tesla.com/press-release/tesla-vehicle-production-deliveries-and-date-financial-results-webcast-fourth-quarter-2023
# https://ir.tesla.com/press-release/tesla-fourth-quarter-2024-production-deliveries-and-deployments
EXAMPLE = {
    "task": "Report both annual totals and cite each source. [1] Tesla delivered 1,808,581 vehicles in 2023. [2] Tesla delivered 1,789,226 vehicles in 2024.",
    "output": "In 2024, Tesla delivered 1789226 vehicles [2]. In 2023, Tesla delivered 1808581 vehicles [1].",
}

_LABEL = r"\[([A-Za-z0-9_-]{1,32})\]"
_NUMBER = re.compile(r"(?<![\w.,])(?:[1-9][0-9]{0,2}(?:,[0-9]{3})+|0|[1-9][0-9]*)(?:\.[0-9]+)?(?![\w,]|\.[0-9])")


def _number(match):
    integer, _, fraction = match[0].replace(",", "").partition(".")
    return (integer + "." + fraction.rstrip("0")).rstrip(".")


def _fact(text):
    # Only move a leading date on a single clause. Preserve e.g. 'by' vs 'in'.
    text = " ".join(text.split())
    dated = re.fullmatch(r"(In [0-9]{4}|On [0-9]{4}-[0-9]{2}-[0-9]{2}), (.+)", text)
    if dated and not re.search(r"\b(?:and|or|but|while|in|on)\b", dated[2]):
        text = dated[2] + " " + dated[1].lower()
    text = _NUMBER.sub(_number, text)
    text = re.sub(r"(?<=[0-9]) percent\b", "%", text)
    # For a percentage change, "rose 5%" and "rose by 5%" are equivalent.
    # Keep "rose to 5%" distinct, as well as points, multipliers and signs.
    text = re.sub(r"\b(rose|increased|fell|decreased) (?=\d+(?:\.\d+)?%)", r"\1 by ", text)
    text = re.sub(r"\brose by (?=[0-9])", "increased by ", text)
    return re.sub(r"\bfell by (?=[0-9])", "decreased by ", text)


def _sentences(text):
    # A dotted initialism such as U.S. inside a statement is not a boundary.
    parts = re.split(r"(?<!\b[A-Z]\.[A-Z])\.\s+|[;\n]+", text)
    return [s.strip().removesuffix(".").strip() for s in parts if s.strip()]


def _citations(task, output):
    prompt, *parts = re.split(_LABEL, task)
    if not parts or "[" in prompt or "]" in prompt:
        raise ValueError("Include a labeled excerpt such as [1] Company A shipped 45 units.")
    references, sources = {}, {}
    for label, raw in zip(parts[::2], parts[1::2]):
        facts = _sentences(raw.strip().removeprefix(":").strip())
        if (label in references or len(facts) != 1 or re.search(r"[\[\]?]", raw)
                or not re.search("[A-Za-z]", facts[0])):
            raise ValueError("Use one statement per unique source label.")
        key = _fact(facts[0])
        if key in sources:
            raise ValueError("Use distinct facts for each source.")
        references[label] = facts[0]
        sources[key] = label

    require_cite = bool(re.search(r"\b(?:cite|citing|citations?|attribute|include references)\b", prompt, re.I))
    require_all = bool(re.search(r"\b(?:both|all|each|every)\b", prompt, re.I))
    # Allow both "fact [1]." and "fact. [1]" as trailing citations.
    output = re.sub(r"\.\s*" + _LABEL + r"(?=\s|$)", r" [\1].", output)
    # Split only after a citation, and still require a complete second claim.
    output = re.sub(r"(?<=\]),?\s+(?:and|while|but)\s+([a-z]{3,} )?",
                    lambda m: "\n" + (m[1] or "").capitalize(), output)
    strengths, errors, seen = [], [], {}
    credit = 0
    for sentence in _sentences(output):
        cite = re.search(_LABEL + "$", sentence)
        label = cite[1] if cite else None
        claim = sentence[:cite.start()].strip() if cite else sentence
        if not claim or re.search(r"[\[\]]", claim):
            raise ValueError("Use one trailing citation per statement.")
        key = _fact(claim)
        if key in seen:
            if seen[key] != label:
                raise ValueError("Repeated assertion has inconsistent attribution.")
            continue
        seen[key] = label
        source = sources.get(key)
        if label and label not in references:
            errors.append(f"Unknown source [{label}] for “{claim}”.")
        elif label and label != source:
            if source:
                errors.append(f"“{claim}” matches [{source}] and was attributed to [{label}].")
            else:
                errors.append(f"“{claim}” differs from [{label}] “{references[label]}”.")
        elif not source:
            errors.append(f"No supplied excerpt matches “{claim}”.")
        elif not label and require_cite:
            credit += 6
            errors.append(f"“{claim}” matches [{source}] but lacks the requested citation.")
        else:
            credit += 10
            strengths.append(f"[{source}] supports “{claim}”.")
    if not seen:
        raise ValueError("Supply at least one statement to assess.")
    if require_all:
        for key, source in sources.items():
            if key not in seen:
                errors.append(f"Missing requested fact [{source}] “{references[source]}”.")
    # Each distinct claim earns 10 for a match, 6 for a missing required
    # citation and 0 for any unsupported assertion or incorrect attribution.
    score = credit / max(len(seen), len(references) if require_all else 0)
    return _grade(score, strengths, errors)


def _grade(score, strengths, errors):
    score = round(score, 6)
    rating = ("Excellent" if score == 10 else "Good" if score >= 8 else
              "Acceptable" if score >= 6 else "Poor" if score > 0 else "Fails")
    return dict(rating=rating, score=score, strengths=strengths, errors=errors)


_COMPARE = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt,
            "=": operator.eq, "at least": operator.ge, "at most": operator.le, "exactly": operator.eq}
_FORMAT = re.compile(r"(?:return|produce|output|write|give|generate|provide|respond with) (?:only )?(?:an? )?(?:valid )?(JSON(?: object| array)?|CSV|plain text)"
                     r"(?: with (exactly |required )?(?:the )?(keys|columns|fields) ([\w.-]+(?:(?:\s*,\s*| and )[\w.-]+)*))?", re.I)
_WORDS = "one two three four five six seven eight nine ten".split()
_COUNT = re.compile(r"(?:(?:return|write|give|use|respond in|respond with|provide) )?"
                    r"(?:(exactly|at most|at least) )?(\d{1,6}|" + "|".join(_WORDS) +
                    r") (words?|lines?|bullet points?|bullets?|rows?|items?)", re.I)
_LITERAL = re.compile(r'(include|exclude|do not include|start with|end with|return exactly) "([^"]+)"', re.I)
_NUMERIC = re.compile(r"([\w.-]+) (?:must be )?(>=|<=|>|<|=|at least|at most|exactly) (-?\d{1,18}(?:\.\d{1,12})?)", re.I)
_TYPE = re.compile(r"([\w.-]+) must be (?:an? )?(string|number|integer|boolean|array|object)", re.I)


def _requirements(task):
    if not isinstance(task, str) or not task.strip() or len(task) > 4096:
        raise ValueError("Supply a short, explicit task.")
    commands = re.split(r"\s*;\s*|\.\s+|\n+", task.strip().removesuffix("."))
    # Quoting a field name in a JSON or CSV requirement does not make it a literal test.
    header = re.sub(r"""(["'])([\w.-]+)\1""", r"\2", commands[0])
    fmt = _FORMAT.fullmatch(header)
    mode = fmt[1].lower() if fmt else "plain text"
    rules = []
    if fmt:
        commands.pop(0)
        if fmt[3]:
            fields = re.split(r"\s*,\s*| and ", fmt[4], flags=re.I)
            if mode not in ("csv", "json", "json object") or len(set(fields)) != len(fields):
                raise ValueError("Specify unique field names for a CSV or JSON object.")
            rules.append(("fields", fields, mode == "csv" or (fmt[2] or "").lower() == "exactly "))
    for command in commands:
        if match := _COUNT.fullmatch(command):
            op, n, unit = match.groups()
            op = op or "exactly"
            n = n if n.isdigit() else _WORDS.index(n.lower()) + 1
            unit = unit.lower().removesuffix("s")
            if unit == "row" and mode != "csv" or unit == "item" and mode not in ("json", "json array"):
                raise ValueError("Use rows for CSV and items for JSON arrays.")
            rules.append(("count", unit, op.lower(), int(n)))
        elif match := _LITERAL.fullmatch(command):
            rules.append(("literal", match[1].lower(), match[2]))
        elif (match := _NUMERIC.fullmatch(command)) and mode != "plain text":
            rules.append(("numeric", match[1], match[2].lower(), Decimal(match[3])))
        elif (match := _TYPE.fullmatch(command)) and mode.startswith("json"):
            rules.append(("type", match[1], match[2].lower()))
        else:
            raise ValueError(f"Cannot assess this requirement objectively: {command[:100]}")
    if not rules and mode == "plain text":
        raise ValueError("Provide a count, literal or structured format requirement.")
    return mode, rules


def _object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON keys")
    return obj


def _invalid_constant(token):
    raise ValueError(f"{token} is not a JSON number")


def _parse(mode, result):
    if mode.startswith("json"):
        data = json.loads(result, parse_float=Decimal, parse_int=Decimal, object_pairs_hook=_object,
                          parse_constant=_invalid_constant)
        if mode == "json array" and not isinstance(data, list) or mode == "json object" and not isinstance(data, dict):
            raise ValueError(f"expected {mode}")
        return list(data) if isinstance(data, dict) else [], data if isinstance(data, list) else [data]
    if mode == "csv":
        table = list(csv.reader(io.StringIO(result, newline=""), strict=True))
        if not table or not table[0] or not all(c.strip() for c in table[0]) or len(set(table[0])) != len(table[0]):
            raise ValueError("expected a CSV header with unique nonempty names")
        if any(len(row) != len(table[0]) for row in table[1:]):
            raise ValueError("CSV row width differs from the header")
        return table[0], [dict(zip(table[0], row)) for row in table[1:]]
    return [], []


def _check(rule, mode, result, fields, rows):
    kind, subject, *args = rule
    if kind == "fields":
        if mode == "csv":
            ok = fields == subject
        elif args[0]:
            ok = set(fields) == set(subject)
        else:
            ok = set(subject) <= set(fields)
        return ok, f"expected fields {', '.join(subject)}, found {', '.join(fields) or 'none'}"
    if kind == "literal":
        value = args[0]
        checks = {"include": value in result, "exclude": value not in result, "do not include": value not in result,
                  "start with": result.startswith(value), "end with": result.endswith(value), "return exactly": result == value}
        return checks[subject], f'{subject} "{value}"'
    if kind == "count":
        op, limit = args
        if subject == "word":
            actual = len(result.split())
        elif subject == "line":
            actual = len(result.splitlines())
        elif subject in ("bullet point", "bullet"):
            lines = [line for line in result.splitlines() if line.strip()]
            actual = sum(bool(re.match(r"\s*[-*•]\s+\S", line)) for line in lines)
            if actual != len(lines):
                return False, "expected only bullet points"
        elif subject == "item" and not result.lstrip().startswith("["):
            return False, "expected an array for the item count"
        else:
            actual = len(rows)
        return _COMPARE[op](actual, limit), f"{op} {limit} {subject}(s), found {actual}"
    if not rows:
        return False, f"no rows to check {subject}"
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict) or subject not in row:
            return False, f"missing {subject} in record {index}"
        value = row[subject]
        if kind == "type":
            name = args[0]
            if name == "integer":
                ok = isinstance(value, Decimal) and value == value.to_integral_value()
            else:
                ok = isinstance(value, {"string": str, "boolean": bool, "number": Decimal, "object": dict, "array": list}[name])
            if not ok:
                return False, f"expected {subject} to be {name} in record {index}"
        else:
            op, target = args
            if mode == "csv" and re.fullmatch(r"-?\d+(?:\.\d+)?", value):
                value = Decimal(value)
            if not isinstance(value, Decimal) or not _COMPARE[op](value, target):
                return False, f"record {index} violates {subject} {op} {target}"
    return True, f"{subject} meets the requirement in {len(rows)} record(s)"


def _constraints(task, output):
    # Score only when every instruction was parsed. Invalid syntax is a hard
    # failure because individual values cannot be checked independently.
    mode, rules = _requirements(task)
    try:
        fields, rows = _parse(mode, output)
    except (ValueError, csv.Error, RecursionError, InvalidOperation) as exc:
        return _grade(0, [], [f"Invalid {mode} output. {exc}"])
    strengths = [f"Valid {mode.upper()} output."] if mode != "plain text" else []
    errors = []
    for rule in rules:
        ok, detail = _check(rule, mode, output, fields, rows)
        (strengths if ok else errors).append(detail)
    return _grade(10 * len(strengths) / (len(strengths) + len(errors)), strengths, errors)


def _arithmetic(text):
    # Restrict both the grammar and AST. No user text is executed.
    text = text.replace("×", "*").replace("÷", "/").replace("−", "-")
    for token, symbol in (("times", "*"), ("multiplied by", "*"), ("divided by", "/"),
                          ("plus", "+"), ("minus", "-")):
        text = re.sub(rf"\b{token}\b", symbol, text, flags=re.I)
    text = re.sub(r"(\d+(?:\.\d+)?)%\s+of ", r"(\1/100)*", text, flags=re.I)
    if not re.fullmatch(r"[0-9.()+*/ -]{1,120}", text):
        raise ValueError("Expected a short arithmetic expression.")
    functions = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

    def value(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return Fraction(ast.get_source_segment(text, node))
        if isinstance(node, ast.UnaryOp) and type(node.op) in (ast.UAdd, ast.USub):
            return value(node.operand) * (-1 if isinstance(node.op, ast.USub) else 1)
        if isinstance(node, ast.BinOp) and type(node.op) in functions:
            return functions[type(node.op)](value(node.left), value(node.right))
        raise ValueError("Only addition, subtraction, multiplication and division are supported.")

    try:
        tree = ast.parse(text, mode="eval")
        if not isinstance(tree.body, ast.BinOp):
            raise ValueError("Expected a calculation.")
        return value(tree.body)
    except (SyntaxError, ZeroDivisionError) as exc:
        raise ValueError("Invalid calculation.") from exc


def _calculate(task, output):
    expression = re.sub(r"^(?:what is|what's|calculate|compute|evaluate|solve)\s+", "", task, flags=re.I)
    expression = expression.rstrip("?.").removesuffix("=").strip()
    expected = _arithmetic(expression)
    claim = re.sub(r"^(?:the )?(?:answer|result)(?: is |:\s*)", "", output, flags=re.I).removesuffix(".")
    if "=" in claim:
        stated, _, claim = claim.partition("=")
        if _arithmetic(stated.strip()) != expected:
            return _grade(0, [], [f"The stated calculation differs from {expression} = {expected}."])
    claim = claim.strip()
    if not re.fullmatch(r"[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+|/[1-9]\d*)?", claim):
        raise ValueError("Need a single numeric answer or equation.")
    actual = Fraction(claim.replace(",", ""))
    if actual == expected:
        return _grade(10, [f"Correct calculation of {expression} = {expected}."], [])
    return _grade(0, [], [f"{expression} equals {expected}, received {claim}."])


def _short_answer(task, output, key):
    question, answer = task[:key.start()].strip(), task[key.end():].strip()
    if not answer or len(answer) > 512 or len(_sentences(answer)) != 1:
        raise ValueError("Supply one reference answer.")
    if _CALCULATION.match(question):
        if _calculate(question, answer)["score"] != 10:
            raise ValueError("The supplied key conflicts with the calculation.")
        if key[1].lower() != "expected output":
            return _calculate(question, output.strip())
    if key[1].lower() == "expected output":
        if output == answer:
            return _grade(10, ["The output matches the expected text exactly."], [])
        return _grade(0, [], ["The output differs from the required text."])
    # A short answer and its declarative form may be equivalent only when
    # the question supplies the same subject and verb. Preserve negations.
    q = re.fullmatch(r"(?:who|what) (is|was|are|were) ([\w .,\'’/-]+)\?", question, re.I)
    relation = None
    if q:
        subject = re.escape(q[2])
        relation = rf"(?i:{subject} {q[1]}) (.+)"
    def simplify(value):
        value = value.strip().removesuffix(".")
        if relation and (statement := re.fullmatch(relation, value)):
            value = statement[1]
        return _fact(value)
    if key[1].lower() in {"source", "passage", "reference"}:
        if not relation or not re.fullmatch(relation, answer.removesuffix(".")):
            raise ValueError("A source passage must directly state the answer to the question.")
    answer = answer.removesuffix(".")
    if simplify(answer) == simplify(output):
        return _grade(10, [f"Matches the supplied answer “{answer}”."], [])
    return _grade(0, [], [f"Expected “{answer}”, received “{output[:180].removesuffix('.')}”."])


_CALCULATION = re.compile(r"^(?:(?:what is|what's|calculate|compute|evaluate|solve)\s+)?[0-9(+−-]", re.I)
_KEY = re.compile(r"\b(reference answer|expected answer|answer key|correct answer|ground truth|expected output|reference|source|passage)\s*:\s*", re.I)


def solve(task=None, output=None, **extra):
    if extra or not all(isinstance(s, str) and s.strip() and len(s.encode()) <= 4096 for s in (task, output)):
        raise ValueError("Supply nonempty task and output strings up to 4096 bytes each.")
    task = task.strip()
    if literal := re.fullmatch(r"""(?:return|output|say|reply with|respond with|answer with) (?:only |exactly )?(["'])([^"']+)\1\.?""", task, re.I):
        if output == literal[2]:
            return _grade(10, ["Matches the required literal exactly."], [])
        return _grade(0, [], ["Does not match the required literal exactly."])
    keys = list(_KEY.finditer(task))
    if re.search(_LABEL, task) and not (keys and keys[0][1].lower() == "expected output"):
        return _citations(task, output)
    if len(keys) > 1:
        raise ValueError("Multiple reference answers require explicit labels.")
    if keys:
        return _short_answer(task, output, keys[0])
    if not _COUNT.fullmatch(task.removesuffix(".")) and _CALCULATION.match(task):
        return _calculate(task, output.strip())
    return _constraints(task, output)
