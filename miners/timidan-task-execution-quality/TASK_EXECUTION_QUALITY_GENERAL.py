"""Assess explicit job results against schemas, rubrics or deterministic transformations."""
import csv
import io
import json
import operator
import re
from datetime import datetime
from decimal import Decimal, Inexact, InvalidOperation, localcontext
from statistics import median

EXAMPLE = {
    "task": "Return CSV with columns sku,qty. Exactly 2 rows. qty must be >= 1.",
    "result": "sku,qty\nAX,3\nBX,0",
}

_COMPARE = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt,
            "=": operator.eq, "at least": operator.ge, "at most": operator.le, "exactly": operator.eq}
_FORMAT = re.compile(r"(?:please )?(?:return|produce|output|write|give|provide|generate|respond with) (?:only )?(?:an? )?(?:valid )?(JSON(?: object| array)?|CSV|plain text)"
                     r"(?: (with|of) (.+))?", re.I)
_WORDS = "one two three four five six seven eight nine ten".split()
_NUMBER = r"(?:\d{1,6}|" + "|".join(_WORDS) + ")"
_ORDER_SPAN = r"lowest to highest|smallest to largest|highest to lowest|largest to smallest"
_DESCENDING = {"descending", "highest to lowest", "largest to smallest"}
_QUANTITY = r"(?:(?:exactly|at most|at least) )?" + _NUMBER
_ARRAY = re.compile(r"(" + _QUANTITY + r") (objects?|items?)(?:,? each with (.+))?", re.I)
_COUNT = re.compile(r"(?:(?:return|write|give|use|provide|respond in|respond with) )?"
                    r"(?:(exactly|at most|at least) )?(" + _NUMBER +
                    r") (words?|characters?|lines?|bullet points?|bullets?|rows?|items?)", re.I)
_FIELDS = re.compile(r"(?:each (?:object|item|record) must (?:contain|have|include) )?"
                     r"(exactly |only |required )?(?:(?:the|these|the following) )?(?:(" + _NUMBER + r") )?"
                     r"(?:keys|fields|columns|headers)[:,]?\s+(.+)", re.I)
_SIGN = re.compile(r"([\w.-]+) must be (positive|non-?negative|negative)", re.I)
_LITERAL = re.compile(r'(include|exclude|do not include|start with|end with|return exactly) "([^"]+)"', re.I)
_NUMERIC = re.compile(r"([\w.-]+) (?:must be )?(>=|<=|>|<|=|at least|at most|exactly) (-?\d{1,18}(?:\.\d{1,12})?)", re.I)
_TYPE = re.compile(r"([\w.-]+) must be (?:an? )?(string|number|integer|boolean|array|object|non-?empty string|"
                   r"(?:positive|negative|non-?negative) (?:integer|number))", re.I)
_EQUAL = re.compile(r"""(?:the )?(["']?)([\w.-]+)\1(?: field)? must (?:equal|be exactly|be) """
                    r'(".*"|true|false|null|-?\d+(?:\.\d+)?)', re.I)
_RANGE = re.compile(r"([\w.-]+) must be (?:an? )?(integer|number) between "
                    r"(-?\d+(?:\.\d+)?) and (-?\d+(?:\.\d+)?)(?:,? (inclusive|exclusive))?", re.I)


def _requirements(task):
    literal = re.fullmatch(r"(?:return|write|print|output|reply with|respond with|answer with) "
                           r"(?:exactly|only|just) (?:the )?(?:word|token|string|text|code) "
                           r'(?:"([^"\n]+)"|([\w-]+))(?: and nothing else| without (?:any )?'
                           r'(?:other|extra|additional) (?:text|words|commentary))?\.?', task.strip(), re.I)
    if literal:
        return "plain text", [("literal", "return exactly", literal[1] or literal[2])]
    # Explicit JSON assignments share the existing typed equality checks.
    literal, exact = re.subn(r"\. (?:use|include|return|output) no (?:other|extra) (?:fields|keys)$", "",
                             task.strip().removesuffix("."), flags=re.I)
    values = re.fullmatch(r"(?:return|give|output) (?:the (?:[\w-]+ ){0,3}details as )?(?:a )?JSON(?: object)? with (.+)",
                          literal, re.I)
    if values and re.search(r"\bset to\b", values[1], re.I):
        fields = {}
        for item in re.split(r",\s*(?:and )?| and ", values[1], flags=re.I):
            pair = re.fullmatch(r'("[\w-]+"|[\w-]+) set to ("[^"]*"|[\w-]+(?:\.\d+)?)', item, re.I)
            if not pair or pair[1].strip('"') in fields:
                raise ValueError("Expected unique literal JSON assignments.")
            token = pair[2]
            typed = token.startswith('"') or re.fullmatch(r"true|false|null|-?\d+(?:\.\d+)?", token)
            fields[pair[1].strip('"')] = _json(token) if typed else token
        rules = [("equal", k, v) for k, v in fields.items()]
        if exact:
            rules.append(("fields", list(fields), True))
        return "json object", rules
    commands = re.split(r"\s*;\s*|\.\s+|\n+", task.strip().removesuffix("."))
    def unquote(command):
        return re.sub(r"""(["'\x60])([\w.-]+)\1""", r"\2", command).replace(", and ", ", ")

    fmt = _FORMAT.fullmatch(unquote(commands[0]))
    mode = fmt[1].lower() if fmt else "plain text"
    rules = []
    if fmt:
        commands.pop(0)
        if fmt[3] and mode == "json array":
            array = _ARRAY.fullmatch(fmt[3])
            if not array:
                raise ValueError("Specify the item count and optional fields per JSON object.")
            commands.insert(0, array[1] + " items")
            if array[2].lower().startswith("object"):
                rules.append(("objects", None))
            if array[3]:
                if not _FIELDS.fullmatch(array[3]):
                    raise ValueError("Specify named fields for each object.")
                commands.insert(1, array[3])
        elif fmt[3]:
            if fmt[2].lower() != "with" or not _FIELDS.fullmatch(fmt[3]):
                raise ValueError("Specify the required fields after the output format.")
            commands.insert(0, fmt[3])
    for command in commands:
        if mode != "plain text" and (fields := _FIELDS.fullmatch(unquote(command))):
            if command.lower().startswith("each ") and mode != "json array":
                raise ValueError("Specify a JSON array for per-object fields.")
            names = []
            for entry in re.split(r"\s*,\s*| and ", fields[3], flags=re.I):
                field = re.fullmatch(r"([\w.-]+)(?:\s*\(([^()]+)\))?", entry)
                if not field or field[1] in names:
                    raise ValueError("Use unique field names and explicit field types.")
                names.append(field[1])
                if field[2]:
                    typed = f"{field[1]} must be {field[2]}"
                    if not mode.startswith("json") or not _TYPE.fullmatch(typed):
                        raise ValueError("Unsupported inline field type.")
                    commands.append(typed)
            if fields[2]:
                count = int(fields[2]) if fields[2].isdigit() else _WORDS.index(fields[2].lower()) + 1
                if len(names) != count:
                    raise ValueError("The field count disagrees with the listed names.")
            rules.append(("fields", names, mode == "csv" or (fields[1] or "").lower() in {"exactly ", "only "}))
            continue
        if mode == "csv":
            command = re.sub(r"\bdata (rows?)$", r"\1", command, flags=re.I)
        if mode != "plain text":
            if mode in ("csv","json array"):
                command = re.sub(r"^each (?=.+ must )", "", command, flags=re.I)
            command = re.sub(r"^the ([\w.-]+) field must ", r"\1 must ", command, flags=re.I)
        if combined := re.fullmatch(r"([^\"']+) and ((?:include|exclude|do not include|end with|start with) .+)", command, re.I):
            if _COUNT.fullmatch(combined[1]) and _LITERAL.fullmatch(combined[2]):
                command = combined[1]
                commands.append(combined[2])
        if match := _COUNT.fullmatch(command):
            op, n, unit = match.groups()
            op = op or "exactly"
            n = n if n.isdigit() else _WORDS.index(n.lower()) + 1
            unit = unit.lower().removesuffix("s")
            if unit == "row" and mode != "csv" or unit == "item" and mode not in ("json", "json array"):
                raise ValueError("Use rows for CSV and items for JSON arrays.")
            rules.append(("count", unit, op.lower(), int(n)))
        elif mode == "plain text" and (marker := re.fullmatch(
                r"each bullet(?: point)? must (?:start|begin) with (?:a |an )?(hyphen|asterisk)", command, re.I)):
            rules.append(("bullet_marker", "-" if marker[1].lower() == "hyphen" else "*"))
        elif match := _LITERAL.fullmatch(command):
            rules.append(("literal", match[1].lower(), match[2]))
        elif mode.startswith("json") and (match := _EQUAL.fullmatch(command)):
            rules.append(("equal", match[2], _json(match[3])))
        elif mode.startswith("json") and (match := _RANGE.fullmatch(unquote(command))):
            low, high = Decimal(match[3]), Decimal(match[4])
            if low >= high:
                raise ValueError("Specify increasing numeric bounds.")
            rules.append(("range", match[1], match[2].lower(), low, high, (match[5] or "").lower()))
        elif mode != "plain text" and (match := _SIGN.fullmatch(unquote(command))):
            op = {"positive": ">", "negative": "<", "nonnegative": ">="}[match[2].lower().replace("-", "")]
            rules.append(("numeric", match[1], op, Decimal(0)))
        elif (match := _NUMERIC.fullmatch(unquote(command))) and mode != "plain text":
            rules.append(("numeric", match[1], match[2].lower(), Decimal(match[3])))
        elif (match := _TYPE.fullmatch(unquote(command))) and mode.startswith("json"):
            rules.append(("type", match[1], match[2].lower()))
        elif re.match(r"(?:copy|transcribe|extract) .+ from .+", command, re.I):
            raise ValueError("No independent source value could be extracted for this comparison.")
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
        data = _json(result)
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
    if kind == "objects":
        return all(isinstance(row, dict) for row in rows), "expected an array of objects"
    if kind == "fields":
        if mode == "json array":
            for index, row in enumerate(rows, start=1):
                if (not isinstance(row, dict) or not set(subject) <= row.keys()
                        or args[0] and len(row) != len(subject)):
                    return False, f"record {index} expected fields {', '.join(subject)}"
            return bool(rows), "no objects to check for required fields"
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
    if kind == "bullet_marker":
        lines = [line.strip() for line in result.splitlines() if line.strip()]
        ok = bool(lines) and all(re.match(re.escape(subject) + r"\s+\S", line) for line in lines)
        return ok, f"each bullet must start with {subject}"
    if kind == "count":
        op, limit = args
        if subject == "word":
            actual = len(result.split())
        elif subject == "line":
            actual = len(result.splitlines())
        elif subject == "character":
            actual = len(result)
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
    ambiguous_boundary = False
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict) or subject not in row:
            return False, f"missing {subject} in record {index}"
        value = row[subject]
        if kind == "equal":
            if type(value) is not type(args[0]) or value != args[0]:
                target = str(args[0]) if isinstance(args[0], Decimal) else repr(args[0])
                return False, f"record {index} expected {subject} to equal {target}"
        elif kind == "range":
            name, low, high, policy = args
            if (not isinstance(value, Decimal) or name == "integer" and value != value.to_integral_value()
                    or not low <= value <= high or policy == "exclusive" and value in (low, high)):
                return False, f"record {index} violates {subject} {name} range {low} to {high} {policy}".rstrip()
            if not policy and value in (low, high):
                ambiguous_boundary = True
        elif kind == "type":
            modifier, _, name = args[0].rpartition(" ")
            ok = isinstance(value, _TYPES[name]) and (name != "integer" or value == value.to_integral_value())
            if ok and modifier:
                if name == "string":
                    ok = bool(value)
                else:
                    op = {"positive": ">", "negative": "<", "nonnegative": ">="}[modifier.replace("-", "")]
                    ok = _COMPARE[op](value, 0)
            if not ok:
                return False, f"expected {subject} to be {args[0]} in record {index}"
        else:
            op, target = args
            if mode == "csv" and re.fullmatch(r"-?\d+(?:\.\d+)?", value):
                value = Decimal(value)
            if not isinstance(value, Decimal) or not _COMPARE[op](value, target):
                return False, f"record {index} violates {subject} {op} {target}"
    if ambiguous_boundary:
        raise ValueError(f"Specify whether the bounds for {subject} are inclusive or exclusive.")
    return True, f"{subject} meets the requirement in {len(rows)} record(s)"


def _verdict(checks, label):
    passed = total = 0
    failures = []
    for count, (weight, ok, detail) in enumerate(checks, 1):
        if count > 4096:
            raise ValueError("Too many individual checks.")
        total += weight
        if ok:
            passed += weight
        elif len(failures) < 4:
            failures.append(detail)
    if not total:
        raise ValueError("Provide a checkable requirement.")
    verdict = "satisfies" if passed == total else "partially_satisfies" if passed else "fails"
    reason = f"{passed}/{total} {label}."
    if failures:
        reason += " Failed checks include " + "; ".join(failures) + "."
    return dict(verdict=verdict, reason=reason, score=round(10 * passed / total, 6))


def _json(text):
    return json.loads(text, parse_float=Decimal, parse_int=Decimal,
                      object_pairs_hook=_object, parse_constant=_invalid_constant)


_TYPES = {"object": dict, "array": list, "integer": Decimal, "number": Decimal,
          "string": str, "boolean": bool, "null": type(None)}
_KEYWORDS = {"object": {"required", "properties", "additionalProperties"},
             "array": {"items", "minItems", "maxItems"}, "string": {"minLength", "maxLength"},
             "integer": {"minimum", "maximum"}, "number": {"minimum", "maximum"}}


def _validate_schema(spec, depth=0):
    # Check even optional fields before judging. Unrecognized requirements
    # must not disappear just because the result omitted a property.
    if not isinstance(spec, dict) or depth > 12:
        raise ValueError("Expected a small JSON Schema object.")
    kind = spec.get("type")
    if not isinstance(kind, str) or kind not in _TYPES:
        raise ValueError("Each schema level must declare a single supported type.")
    if set(spec) - {"type", "title", "description", "enum", "const"} - _KEYWORDS.get(kind, set()):
        raise ValueError("Unsupported schema keyword for " + kind)
    if "enum" in spec and (not isinstance(spec["enum"], list) or not spec["enum"]):
        raise ValueError("Expected a nonempty enum.")
    for option in spec.get("enum", []) + [spec.get("const")]:
        if isinstance(option, (list, dict)):
            raise ValueError("Only scalar enum and const values are supported.")
    for low, high in (("minItems", "maxItems"), ("minLength", "maxLength"), ("minimum", "maximum")):
        for key in (low, high):
            if key in spec:
                n = spec[key]
                if not isinstance(n, Decimal) or (low != "minimum" and (n < 0 or n != n.to_integral_value())):
                    raise ValueError("Invalid bound for " + key)
        if low in spec and high in spec and spec[low] > spec[high]:
            raise ValueError("Reversed schema bounds.")
    required, props = spec.get("required", []), spec.get("properties", {})
    if (not isinstance(props, dict) or not isinstance(required, list)
            or not all(isinstance(k, str) for k in required) or len(set(required)) != len(required)
            or type(spec.get("additionalProperties", True)) is not bool):
        raise ValueError("Invalid property requirements.")
    for nested in props.values():
        _validate_schema(nested, depth+1)
    if "items" in spec:
        _validate_schema(spec["items"], depth+1)


def _inspect(spec, value, path="$"):
    kind = spec["type"]
    valid = isinstance(value, _TYPES[kind]) and (kind != "integer" or value == value.to_integral_value())
    yield 1, valid, f"{path} expected {kind}"
    if not valid:
        return
    for key in ("enum", "const"):
        if key in spec:
            options = spec[key] if key == "enum" else [spec[key]]
            ok = any(type(value) is type(item) and value == item for item in options)
            yield 1, ok, f"{path} violates {key}"
    for key in ("minItems", "minLength", "minimum", "maxItems", "maxLength", "maximum"):
        if key in spec:
            actual = value if key in ("minimum", "maximum") else len(value)
            ok = actual >= spec[key] if key.startswith("min") else actual <= spec[key]
            yield 1, ok, f"{path} violates {key} {spec[key]}"
    if kind == "object":
        props = spec.get("properties", {})
        for name in spec.get("required", []):
            yield 1, name in value, f"{path} missing {name}"
        if spec.get("additionalProperties") is False:
            extras = value.keys() - props.keys()
            yield 1, not extras, f"{path} unexpected fields {', '.join(sorted(extras))}"
        for name, nested in props.items():
            if name in value:
                yield from _inspect(nested, value[name], path + "." + name)
    elif kind == "array" and "items" in spec:
        for i, item in enumerate(value):
            yield from _inspect(spec["items"], item, f"{path}[{i}]")


def _balance(opening, inflow, sold, other_stock_changes):
    expected = opening + inflow - sold + other_stock_changes
    if expected < 0:
        raise ValueError("Sales exceed available stock.")
    return expected


def _closing_count(task, result):
    """Account for one stated opening quantity, sales and receipts in a closed narrative."""
    ledger = re.fullmatch(
        r"(?:the )?(?:stock card|inventory|stock ledger) (?:shows|records) (\d{1,9}) (?:[a-z-]+ )?([a-z-]+) "
        r"at opening and (\d{1,9}) (sold|dispatched|received|shipped),? with no other movements\. "
        r"how many \2 (?:remain|are left)\? (?:return|give) only the number\.?", " ".join(task.lower().split()))
    if ledger:
        incoming = ledger[4] == "received"
        expected = _balance(int(ledger[1]), int(ledger[3]) if incoming else 0, 0 if incoming else int(ledger[3]), 0)
        return _verdict([(1, result.strip() == str(expected), f"expected {expected} {ledger[2]}")],
                        "closing inventory checks passed")
    source = re.fullmatch(
        r"(?:at opening,? there were|opening stock:?) (\d{1,9}) ([a-z-]+)(?: on the shelf| in stock)?[.;] "
        r"(.+?)[.;] (?:report|give|return|calculate) (?:the )?closing (?:count|stock|inventory) as an integer\.?",
        " ".join(task.lower().split()))
    if not source:
        return None
    movements = {}
    for event in re.split(r",? and |[.;] ", source[3]):
        change = re.fullmatch(r"(?:we )?(sold|received) (no|\d{1,9})(?: (?:stock|units|" + source[2] + r"))?", event)
        if not change or change[1] in movements:
            raise ValueError("Expected one sale and one receipt count for the same item.")
        movements[change[1]] = 0 if change[2] == "no" else int(change[2])
    if len(movements) != 2:
        raise ValueError("Supply both sales and receipts.")
    expected = _balance(int(source[1]), movements["received"], movements["sold"], 0)
    answer = re.fullmatch(r"-?\d{1,10}", result.strip())
    return _verdict([(1, bool(answer) and int(answer[0]) == expected, f"expected {expected} {source[2]}")],
                    "closing inventory checks passed")


def _inventory(record, result):
    """Balance one item from independently supplied opening, inflow and sales counts."""
    instruction = record.get("instruction")
    request = re.fullmatch(
        r"(?:report|return|give|calculate|state) (?:the )?(?:(?:number|count) of )?"
        r"(unsold|remaining|closing) ([a-z]+)(?: (?:at|after) (?:closing|close|the end of the day))?"
        r"(?: at [\w' -]+)?\.?", instruction, re.I) if isinstance(instruction, str) else None
    if not request or re.search(r"\b(?:and|or|if|unless|except|not|before|without)\b", instruction, re.I):
        raise ValueError("Expected an explicit closing inventory request.")
    label, item = (word.lower() for word in request.groups())
    counts = {}
    for key, value in record.items():
        if key in ("instruction", "date"):
            continue
        role = key.removeprefix(item + "_").removesuffix("_" + item)
        if role in ("baked", "made", "received", "produced", "added"):
            role = "inflow"
        if (role in counts or not isinstance(value, Decimal) or value.copy_abs() >= 10**18
                or value != value.to_integral_value() or value < 0 and role != "other_stock_changes"):
            raise ValueError("Use one explicit integer count for each inventory movement.")
        counts[role] = value
    if set(counts) != {"opening", "inflow", "sold", "other_stock_changes"}:
        raise ValueError("Supply opening stock, additions, sales and other net changes.")
    expected = _balance(**counts)
    data = _json(result)
    if isinstance(data, dict):
        if "date" in data and ("date" not in record or data["date"] != record["date"]):
            return _verdict([(1, False, "wrong or unsupported stock date")], "inventory checks passed")
        data.pop("date", None)
        if len(data) != 1 or next(iter(data)) not in (label + "_" + item, item + "_" + label):
            raise ValueError("Expected a single closing quantity for the requested item.")
        data = next(iter(data.values()))
    return _verdict([(1, isinstance(data, Decimal) and data == expected, f"expected {expected} {item}")],
                    f"closing inventory checks passed for {item}")


def _json_task(text, result, bare):
    try:
        spec = _json(text)
        if bare and isinstance(spec, dict) and "instruction" in spec:
            return _inventory(spec, result)
        _validate_schema(spec)
    except (RecursionError, InvalidOperation) as exc:
        raise ValueError("Unsupported schema size or number.") from exc
    try:
        data = _json(result)
    except (ValueError, InvalidOperation, RecursionError) as exc:
        return dict(verdict="fails", score=0, reason=f"Invalid JSON output. {exc}")
    return _verdict(_inspect(spec, data), "JSON schema checks passed")


def _rubric(task):
    # Require one weighted check per line, with an explicit point value.
    commands, weights = [], []
    for line in re.split(r"[\n;]+", task.strip()):
        line = re.sub(r"^(?:[-*•]|\d+[.)])\s+", "", line.strip())
        match = re.fullmatch(r"(.+?)\s*\((\d{1,4}) (?:points?|pts?)\)\.?", line, re.I)
        if match:
            command, points = match.groups()
        elif prefix := re.fullmatch(r"(\d{1,4}) (?:points?|pts?)(?::\s*| for )(.+)", line, re.I):
            points, command = prefix.groups()
        else:
            raise ValueError("Use one criterion per line and specify its point value.")
        if not int(points):
            raise ValueError("Use positive point values.")
        command = command.rstrip(".")
        if not commands and re.fullmatch(r"(?:valid )?(?:json(?: object| array)?|csv)", command, re.I):
            command = "Return " + command
        commands.append(command)
        weights.append(int(points))
    return "\n".join(commands), weights


def _numbers(text):
    if text.startswith("["):
        values = _json(text)
        if isinstance(values, list) and all(type(x) is Decimal for x in values):
            return values
    elif re.fullmatch(r"-?\d+(?:\.\d+)?(?:,\s*-?\d+(?:\.\d+)?)*", text):
        return [Decimal(x.strip()) for x in text.split(",")]
    raise ValueError("Use a numeric list.")


def _count_summary(task, result):
    # Two bounded decimal operands, with no unit conversions or implied rounding.
    number = r"(-?\d{1,10}(?:\.\d{1,4})?)"
    product = re.fullmatch(
        rf"(?:(?:calculate|compute|evaluate|find) {number} (?:times|multiplied by|[x×*]) {number}|"
        rf"multiply {number} by {number})(?:,? and|\.)(?: return| give| output) (?:only|just) "
        r"(?:the )?(?:product|result|number|answer)\.?", task, re.I)
    if not product:
        product = re.fullmatch(
            r"(?:what is|return|give|output|compute|calculate|find) (?:only |just )?(?:the )?"
            rf"product of {number} and {number}[.?]?", task, re.I)
    if product:
        left, right = [Decimal(v) for v in product.groups() if v is not None]
        answer = re.fullmatch(r"-?\d{1,20}(?:\.\d{1,8})?", result.strip())
        expected = left * right
        return _verdict([(1, bool(answer) and Decimal(answer[0]) == expected, f"expected product {expected}")],
                        "multiplication checks passed")
    price = re.fullmatch(r"(?:return|give|calculate|compute|find) (?:the )?total (?:cost|price)"
                         r"(?: in ([A-Z]{3}))? (?:of|for) (\d{1,9}) (?:[a-z-]+ ){1,3}at "
                         r"([A-Z]{3}) (\d{1,9}(?:\.\d{1,6})?) (?:each|per unit)\.?", task, re.I)
    if price:
        unit = price[3].upper()
        if price[1] and price[1].upper() != unit:
            raise ValueError("A currency conversion requires an explicit rate.")
        answer = re.fullmatch(r"(?:([A-Z]{3}) )?(\d{1,18}(?:\.\d{1,6})?)(?: ([A-Z]{3}))?", result.strip(), re.I)
        if not answer:
            raise ValueError("A prose cost answer needs further review.")
        expected = Decimal(price[4]) * int(price[2])
        valid = not (answer[1] and answer[3]) and (answer[1] or answer[3] or unit).upper() == unit
        return _verdict([(1, valid and Decimal(answer[2]) == expected, f"expected {unit} {expected}")],
                        "quantity multiplied by unit price")
    # Only combine explicit, labelled quantities in the same unit.
    request = re.fullmatch(r"(?:compute|calculate|find|give|return) (?:the )?total (?:count|number) of (.+?)"
                           r"\. (?:return|give|output) (?:only|just) (?:the number|an integer)\.?", task, re.I)
    if request:
        groups = [re.fullmatch(r"(\d{1,9}) (?:[a-z-]+ )?([a-z-]+)", item, re.I)
                  for item in re.split(r", (?:and )?| and ", request[1], flags=re.I)]
        if len(groups) < 2 or not all(groups) or len({g[2].lower() for g in groups}) != 1:
            raise ValueError("Expected a complete count list with a common unit.")
        return _numeric_summary("sum of " + ", ".join(g[1] for g in groups), result)
    days = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
    record = re.fullmatch(r"([\w-]+) (shipped|sold|received|delivered|made) (\d{1,9}) ([a-z-]+) on "
                          rf"({days}) and (\d{{1,9}}) \4 on ({days})\. How many \4 did \1 ([a-z]+) "
                          r"(?:over those two days|in total|altogether)\?", task, re.I)
    if record:
        verbs = dict(shipped="ship", sold="sell", received="receive", delivered="deliver", made="make")
        if record[5].lower() == record[7].lower() or verbs[record[2].lower()] != record[8].lower():
            raise ValueError("Expected one activity and two distinct days.")
        expected = int(record[3]) + int(record[6])
        pattern = rf"(?:{re.escape(record[1])} {record[2]} )?(\d{{1,10}})(?: {record[4]})?(?: in total| altogether)?\.?"
        answer = re.fullmatch(pattern, result.strip(), re.I)
        if not answer and not re.fullmatch(r"\d{1,10} [a-z-]+\.?", result.strip(), re.I):
            raise ValueError("A free-form answer needs semantic review.")
        return _verdict([(1, bool(answer) and int(answer[1]) == expected, f"expected {expected} {record[4]}")],
                        "combined count checks passed")


def _percentage_change(task, result):
    amount = r"(\d{1,12}(?:\.\d{1,6})?)"
    request = re.fullmatch(
        rf"(?:(?:calculate|compute|find|give|report|what is) (?:the )?)?percent(?:age)? change "
        rf"from {amount} to {amount}[.?]?(?: (include the percent sign|return only the number)\.?)?",
        task, re.I)
    if not request:
        return None
    old,new = Decimal(request[1]),Decimal(request[2])
    if not old:
        raise ValueError("Percentage change needs a nonzero starting value.")
    with localcontext(prec=36) as ctx:
        ctx.clear_flags()
        expected = (new-old)*100/old
        if ctx.flags[Inexact]:
            raise ValueError("A repeating percentage requires a rounding instruction.")
    answer = re.fullmatch(r"([+-]?\d{1,24}(?:\.\d{1,24})?)\s*(%)?",result.strip())
    correct = bool(answer) and Decimal(answer[1])==expected
    if request[3]:
        correct = correct and bool(answer[2]) == request[3].lower().startswith("include")
    return _verdict([(1,correct,f"expected {expected:f}% in the requested format")],
                    "percentage change checks passed")


def _numeric_summary(task, result):
    task = re.sub(rf"^(?:add|sum) (?:the )?({_NUMBER}) (?:[\w-]+ )?(?:counts|numbers|amounts|values)[:,]\s*",
                  r"sum of \1 numbers: ", task, flags=re.I)
    task = re.sub(r",? and (?:return|give|output) only the (?:total|sum)\.?$", "", task, flags=re.I)
    task = re.sub(r"^(?:add(?: up)?|sum) (?=(?:-?\d|\[))", "sum of ", task, flags=re.I)
    request = re.fullmatch(
        r"(?:(?:return|give|calculate|compute|find|report) (?:only |just )?(?:the )?)?"
        r"(median|(?:arithmetic )?mean|sum) of (?:the |these )?"
        rf"(?:(?:({_NUMBER}) )?(?:values|numbers|readings|scores|(?:waiting )?times|durations)"
        r"(?: in (?:seconds|minutes|hours))?:\s*)?(.+?)"
        r"(?:\. (?:return|give|output) (?:only |just )?(?:a single number|the \1))?",
        task.removesuffix("."), re.I)
    if not request:
        return None
    operation = request[1].lower()
    if operation == "sum" and not re.match(r"-?\d|\[", request[3]):
        return None  # A table column or a list of named weights has its own checks.
    values = _numbers(re.sub(r",? and (?=-?\d+(?:\.\d+)?$)", ", ", request[3], flags=re.I))
    if not values or any(not -9 <= v.as_tuple().exponent <= 0 or v.adjusted() >= 15 for v in values):
        raise ValueError("Supply a nonempty list of bounded decimal measurements.")
    if request[2]:
        count = int(request[2]) if request[2].isdigit() else _WORDS.index(request[2].lower()) + 1
        if len(values) != count:
            raise ValueError("The stated count differs from the supplied measurements.")
    with localcontext(prec=36) as ctx:
        ctx.clear_flags()
        if operation == "median":
            expected = median(values)
        else:
            expected = sum(values)
            if operation != "sum":
                expected /= len(values)
        if ctx.flags[Inexact]:
            raise ValueError("A repeating mean needs an explicit rounding rule.")
    answer = re.fullmatch(r"-?\d+(?:\.\d+)?", result.strip())
    return _verdict([(1, bool(answer) and Decimal(answer[0]) == expected, f"expected {operation} {expected}")],
                    f"{operation} checks passed for {len(values)} values")


def _transform(task, result):
    task, array_required = re.subn(r"\. (?:return|give|output) a JSON array$", "", task, flags=re.I)
    task = re.sub(r"\. (?:return|give|output) (?:just |only )?the list$", "", task, flags=re.I)
    sort = re.fullmatch(r"sort (?:these |the )?(?:numbers|integers|values|list) (?:in |from )?"
                        rf"(ascending|descending|{_ORDER_SPAN})(?: order)?"
                        r"(?:,? (?:keeping|retaining|preserving) duplicates)?:\s*(.+)", task, re.I)
    if match := re.fullmatch(r"sort (\[.+\]) in (ascending|descending) order", task, re.I):
        sort = (None, match[2], match[1])
    dedupe = re.fullmatch(r"remove duplicates from (.+?) (?:while )?preserving (?:the original )?order", task, re.I)
    if not sort and not dedupe:
        raise ValueError("Specify a numeric sort or stable deduplication.")
    original = _numbers(sort[2] if sort else dedupe[1])
    if sort and re.match(r"sort (?:these |the )?integers ", task, re.I) and any(n != n.to_integral_value() for n in original):
        raise ValueError("Input list contains non-integers.")
    expected = sorted(original, reverse=sort[1].lower() in _DESCENDING) if sort else list(dict.fromkeys(original))
    if array_required and not result.strip().startswith("["):
        return dict(verdict="fails", score=0, reason="Expected a JSON array.")
    try:
        actual = _numbers(result.strip())
    except (ValueError, InvalidOperation, RecursionError):
        return dict(verdict="fails", score=0, reason="Expected a numeric list as the result.")
    if actual == expected:
        return dict(verdict="satisfies", score=10, reason="The values, multiplicities and order match the requested transformation.")
    if sort and actual == expected[::-1]:
        # Every unequal pair is reversed. Mixed ordering still gets partial credit.
        return dict(verdict="fails", score=0, reason="Every distinct pair is in the opposite order.")
    if sorted(actual) == sorted(expected):
        return dict(verdict="partially_satisfies", score=5, reason="The expected values are present in the wrong order.")
    return dict(verdict="fails", score=0, reason="The supplied values or their multiplicities differ from the requested result.")


def _column(headers, label):
    matches = [i for i, name in enumerate(headers) if label in (name, name + "s")]
    if not matches:
        matches = [i for i, name in enumerate(headers) if name.endswith(" " + label.removesuffix("s"))]
    if len(matches) != 1:
        raise ValueError("Ambiguous or unknown output column.")
    return matches[0]


def _filtered_rows(headers, table, relation, condition):
    if relation in ("marked", "that are"):
        candidates = [i for i, name in enumerate(headers) if name in ("status", "state", "flag") or name.endswith(" status")]
        if len(candidates) != 1:
            raise ValueError("Missing or ambiguous status column.")
        index, op, value = candidates[0], "=", condition
    else:
        condition = re.sub(r"\s*(>=|<=|>|<|=)\s*", r" \1 ", condition)
        predicate = re.fullmatch(r"([\w -]+?) (?:is )?(>=|<=|>|<|=|at least|at most|equals|is|of) (.+)", condition)
        if not predicate:
            raise ValueError("Specify a column and a comparison.")
        name, op, value = predicate.groups()
        index = _column(headers, name)
        if op in ("equals", "is", "of"):
            op = "="
    value = value.strip("\"'")
    if op == "=":
        return [row for row in table if row[index].casefold() == value]
    else:
        if not all(re.fullmatch(r"-?\d+(?:\.\d+)?", s) for s in [value] + [row[index] for row in table]):
            raise ValueError("A numeric comparison needs numeric cells.")
        return [row for row in table if _COMPARE[op](Decimal(row[index]), Decimal(value))]


def _column_total(command, headers, rows, result):
    """Check one total with an optional row filter and no summary rows."""
    query = re.sub(r"[.?!;] (?:reply with|answer with|return|give|output) (?:(?:just|only) )?"
                   r"(?:the |a )?(?:single )?number(?: only)?$", "", command).rstrip("?")
    named = re.fullmatch(r"(?:please )?(?:(?:what is|return|give(?: me)?|provide|output|calculate) (?:only )?(?:the )?)?"
                         r"(?:sum|total) (?:number of |of |for )?(?:the )?([\w -]+?)(?: column)?"
                         r"(?: across all (?:rows|entries|records))?(?: where (.+))?", query)
    question = re.fullmatch(r"how many ([\w-]+(?: [\w-]+){0,3}?)(?: (?:did [\w' -]+|were|are) ([a-z]+))? in total"
                            r"(?: on (monday|tuesday|wednesday|thursday|friday|saturday|sunday))?", query)
    if not named and not question:
        return None
    if any(re.search(r"\b(?:sub[- ]?totals?|totals?|overall|summary|cumulative|all)\b", cell, re.I)
           for row in [headers] + rows for cell in row):
        raise ValueError("Use detail rows without precomputed totals.")
    if named and named[2]:
        rows = _filtered_rows(headers, rows, "where", named[2])
        if not rows:
            raise ValueError("No rows matched the requested filter.")
    labels = [(named or question)[1]]
    if question:
        dated = question[3] and any(re.search(r"\b(?:day|date|\w+day)\b", cell, re.I)
                                   for row in [headers] + rows for cell in row)
        if dated or any(re.search(r"\b" + re.escape(cell.casefold()) + r"\b", query) for row in rows for cell in row):
            raise ValueError("A filtered total needs an explicit row selection.")
    if question and question[2]:
        verb = question[2]
        labels.extend(labels[0] + " " + verb + suffix for suffix in ("", "d", "ed", verb[-1] + "ed"))
    columns = [i for i, name in enumerate(headers) if name in labels or
               any(label.endswith(" " + name) for label in labels[1:])]
    if len(columns) != 1:
        raise ValueError("Specify one unambiguous column to sum.")
    index = columns[0]
    if not all(re.fullmatch(r"-?\d{1,15}(?:\.\d{1,8})?", row[index]) for row in rows):
        raise ValueError("A total requires a numeric value in every row.")
    expected = sum(Decimal(row[index]) for row in rows)
    numeric = re.fullmatch(r"-?\d+(?:\.\d+)?", result.strip())
    if not numeric and query == command.rstrip("?"):
        raise ValueError("Expected a standalone numeric result for comparison.")
    return _verdict([(1, bool(numeric) and Decimal(result.strip()) == expected, f"expected {expected}")],
                    f"total checks passed for {headers[index]} across {len(rows)} rows")


def _total_weight(task, result):
    """Add an explicit, complete list in a single unit, independently of the submitted total."""
    if not re.search(r"\btotal weight in kg\b", task, re.I):
        return None
    qty = r"\d{1,9}(?:\.\d{1,6})?"
    source = re.search(rf"\b(?:the )?({_NUMBER}) (?:parcels|packages|boxes|items) weigh(?:ing)? "
                       rf"({qty} kg(?:(?:, (?:and )?| and ){qty} kg)+)\.(?: |$)", task, re.I)
    if not source:
        return None
    count = int(source[1]) if source[1].isdigit() else _WORDS.index(source[1].lower()) + 1
    weights = re.findall(qty, source[2])
    if len(weights) != count or len(re.findall(r"\d\s*kg\b", task, re.I)) != count:
        raise ValueError("Supply one weight per item.")
    expected = sum(map(Decimal, weights))
    request = (task[:source.start()] + task[source.end():]).strip().rstrip(".")
    checks = []
    if shipment := re.fullmatch(r"(?:for )?shipment ([\w-]+)(?: on \d{4}-\d\d-\d\d)?[,:.] "
                                r"(?:return|provide|output) JSON (?:with|containing) (?:the )?shipment ID and (?:the )?total weight in kg",
                                request, re.I):
        obj = _json(result)
        if not isinstance(obj, dict):
            raise ValueError("Expected a shipment record.")
        checks.append((1, obj.get("shipment_id") == shipment[1], "shipment ID"))
        actual = obj.get("total_weight_kg")
    elif re.fullmatch(r"(?:[\w -]+ has )?(?:give(?: me)?|provide|return|report) (?:just |only )?(?:the )?total weight in kg",
                      request, re.I):
        amount = re.fullmatch(rf"({qty})(?:\s*kg)?", result.strip(), re.I)
        actual = Decimal(amount[1]) if amount else None
    else:
        return None
    checks.append((1, actual == expected, f"expected {expected} kg"))
    return _verdict(checks, "shipment checks passed")


def _capacity(task, result):
    """Compute a grouped capacity or subtract one booking count from a stated capacity."""
    groups = re.fullmatch(rf"(?:what is|give|calculate) the total (?:number of )?([a-z-]+) in ({_NUMBER}) "
                          r"[a-z-]+ (?:with|of) (\d{1,6}) \1 each[?.]?", " ".join(task.lower().split()))
    if groups:
        count = int(groups[2]) if groups[2].isdigit() else _WORDS.index(groups[2]) + 1
        expected = count * int(groups[3])
        actual = re.fullmatch(r"(\d+)(?: " + groups[1] + r")?\.?", result.strip(), re.I)
        if not actual:
            raise ValueError("Expected one unambiguous count.")
        return _verdict([(1, int(actual[1]) == expected, f"expected {expected} {groups[1]}")], "capacity checks passed")
    question = r"how many (seats|places|spots|spaces|tickets|rooms) (?:are )?(?:still )?(?:left|available|free|remain|remaining)"
    text = " ".join(task.lower().split()).rstrip("?")
    if match := re.fullmatch(question + r" (?:if|when) (.+)", text):
        unit, facts = match.groups()
    elif match := re.fullmatch(r"(?:if )?(.+)[,.] " + question, text):
        facts, unit = match.groups()
    else:
        return None
    sold = r"(?:" + unit[:-1] + r"|ticket)s?" if unit in ("seats", "places", "spots") else unit[:-1] + "s?"
    facts = re.sub(r"(?:it )?(?:has )?(sold|booked|reserved) (\d+) (" + sold + r")$", r"\2 \3 \1", facts)
    source = re.fullmatch(
        r"(?:[a-z' -]{1,60} (?:has|holds|offers) (?:a capacity of )?|there are )(\d{1,9}) " + unit +
        r"(?:,? (?:and|but|with) |[.;] )(\d{1,9}) (?:" + sold + r" )?"
        r"(?:(?:are|were|have been|has been|is|was) )?(?:sold|booked|reserved|occupied|taken)", facts)
    if not source or re.search(r"\b(?:no|not|never|unless|except|or)\b", facts):
        raise ValueError("Supply a matching capacity and one sold or reserved count.")
    remaining = int(source[1]) - int(source[2])
    if remaining < 0:
        raise ValueError("Bookings exceed capacity.")
    answer = re.fullmatch(r"(?:there (?:are|is) )?(\d{1,9})(?: " + unit[:-1] +
                          r"s?(?: (?:are |is )?(?:left|available|free|remain|remaining))?)?[.!]?", result.strip(), re.I)
    if not answer:
        raise ValueError("Expected a single remaining capacity count.")
    return _verdict([(1, int(answer[1]) == remaining, f"expected {remaining} {unit}")], "capacity checks passed")


def _place(text):
    if (not re.fullmatch(r"[^\W\d_][\w'’-]*(?: [\w'’-]+){0,4}", text) or
            re.search(r"\b(?:not|or|and|except|instead|via|then|from|to|also|but|unknown|missing|none|null|"
                      r"unavailable|pending|tbd|tba|cancelled|canceled)\b", text, re.I)):
        raise ValueError("Expected one explicit place name.")
    return text


def _ranked_row(instruction, headers, table, result):
    """Project one literal identifier or two graded numbers from a unique extreme row."""
    rank = r"(highest|lowest|maximum|minimum) ([\w-]+(?: [\w-]+){0,2}?)"
    single = re.fullmatch(r"which ([\w-]+) has the " + rank +
                          r"\? (?:return|give|output|provide) (?:only|just) (?:the )?\1", instruction, re.I)
    if single:
        fields, direction, key = [single[1]], single[2], single[3]
    else:
        pair = re.fullmatch(
            r"(?:return|give|output|provide|supply|find|fetch|retrieve) (?:the )?([\w-]+) and ([\w-]+) "
            r"(?:from|for) (?:the )?(?:row with (?:the )?)?" + rank +
            r"( as (?:a )?json(?: object)?)?[.;] (?:(?:award|score) )?([1-9]\d{0,3})(?: points| pts)? "
            r"(?:per|for each) (?:correct numeric field|matching count)", instruction, re.I)
        if not pair:
            return None
        fields, direction, key = [pair[1], pair[2]], pair[3], pair[4]
    columns = [name.casefold() for name in fields + [key]]
    if len(set(columns)) != len(columns) or not set(columns) <= set(headers):
        raise ValueError("Specify distinct output and ranking columns present in the table.")
    if any(re.fullmatch(r"(?:sub[- ]?)?totals?|grand total|overall|summary|all", cell, re.I)
           for row in table for cell in row):
        raise ValueError("Provide detail rows without precomputed totals.")
    def number(text):
        if not re.fullmatch(r"-?(?:0|[1-9]\d{0,14})(?:\.\d{1,8})?", text):
            raise ValueError("Expected an unambiguous number in the source table.")
        return Decimal(text)
    index = headers.index(columns[-1])
    values = [number(row[index]) for row in table]
    best = (max if direction.casefold() in ("maximum", "highest") else min)(values)
    if values.count(best) != 1:
        raise ValueError("Multiple rows share the requested extreme. Supply a tie-break rule.")
    row = table[values.index(best)]
    label = f"for {key} = {best}"
    if single:
        names = [record[headers.index(columns[0])] for record in table]
        if len(set(names)) != len(names):
            raise ValueError("Supply a distinct identifier for each ranked record.")
        expected = row[headers.index(columns[0])]
        if not re.fullmatch(r"[\w][\w .'-]*", expected) or expected.casefold() in ("unknown", "tbd", "none", "null", "na"):
            raise ValueError("Missing or ambiguous output identifier.")
        return _verdict([(1, result.strip() == expected, f"expected only {expected}")], "checks passed " + label)
    expected = {f: number(row[headers.index(f.casefold())]) for f in fields}
    if pair[5] or result.lstrip().startswith("{"):
        try:
            output = _json(result)
        except (ValueError, InvalidOperation, RecursionError):
            output = None
        if not isinstance(output, dict):
            return dict(verdict="fails", score=0, reason="Expected one JSON object with unique fields.")
    else:
        # No format specified. Accept only a complete, labelled comparison.
        output = {}
        for entry in result.split(","):
            field = re.fullmatch(r"([\w-]+)\s*[:=]\s*(\S+)", entry.strip())
            if not field or field[1] not in expected or field[1] in output:
                raise ValueError("Supply an unambiguous labelled count for each requested field.")
            output[field[1]] = number(field[2])
    return _verdict([(int(pair[6]), isinstance(output.get(f), Decimal) and output[f] == value, f"expected {f} = {value}")
                     for f, value in expected.items()], "points earned " + label)


def _selection(task, result):
    """Bind a calculation or an ordered selection to the supplied table."""
    board = re.fullmatch(
        r"(?:give|return|list|output|provide) (?:only|just) (?:the )?(" + _NUMBER + r") route codes? "
        r"(?:serving|to|for) ([^,.]+),? in (reverse )?alphabetical order\.\s*"
        r"(?:dispatch|route|service) board:\s*([^.]+)\.?", task, re.I)
    if board:
        count = int(board[1]) if board[1].isdigit() else _WORDS.index(board[1].lower()) + 1
        target = _place(board[2]).casefold()
        stops = {}
        for row in re.split(r"\s*[,;]\s*", board[4]):
            item = re.fullmatch(r"([a-z0-9][a-z0-9-]{0,15}) (?:goes to|to|serves) (.+)", row, re.I)
            if not item or item[1].casefold() in stops:
                raise ValueError("Supply one destination per unique route code.")
            stops[item[1].casefold()] = item[1], _place(item[2]).casefold()
        expected = sorted((code for code, place in stops.values() if place == target),
                          key=str.casefold, reverse=bool(board[3]))
        if not expected or len(expected) != count:
            raise ValueError("Requested route count disagrees with the board.")
        actual = re.split(r"\s*[,;]\s*|\s+", result.strip())
        return _verdict([(1, sorted(actual) == sorted(expected), f"expected routes {', '.join(expected)}"),
                         (1, actual == expected, "expected those routes in the requested alphabetical order")],
                        "route selection and ordering checks passed")
    lines = [s.strip() for s in task.splitlines() if s.strip()]
    if len(lines) < 3:
        return None
    # Instructions may themselves contain commas. Require a header and at least one data row.
    header = next(((i, sep) for sep in ("|", "\t", ",") for i, s in enumerate(lines[:-1])
                   if sep in s and sep in lines[i+1] and all(re.fullmatch(r"[\w ()-]{1,40}", cell.strip())
                   for cell in s.strip("|").split(sep))), None)
    if not header:
        return None
    start, sep = header
    end = start + 1
    while end < len(lines) and sep in lines[end] and not re.match(
            r"(?:from|using|please|list|return|give|output|provide|extract|show) ", lines[end], re.I):
        end += 1
    instruction = " ".join(lines[:start] + lines[end:]).rstrip(".:")
    command = instruction.casefold()
    if not re.search(r"\b(?:list|return|give|output|provide|extract|show|sum|total|which|find|supply|fetch|retrieve)\b", command):
        return None
    try:
        table = [[cell.strip() for cell in row] for row in csv.reader(
            [s.strip("|") if sep == "|" else s for s in lines[start:end]], delimiter=sep, strict=True)]
    except csv.Error as exc:
        raise ValueError("Malformed source table.") from exc
    headers = [s.casefold() for s in table.pop(0)]
    if sep == "|" and all(re.fullmatch(r":?-+:?", cell) for cell in table[0]):
        table.pop(0)
    if (not table or not all(headers) or len(set(headers)) != len(headers) or
            any(len(row) != len(headers) or not all(row) for row in table)):
        raise ValueError("Expected complete rows and unique column names.")
    ranked = _ranked_row(instruction, headers, table, result)
    if ranked is not None:
        return ranked
    lookup = re.fullmatch(r"(?:return|give|output|extract) (?:only|just) (?:the )?([\w -]+?) for "
                          r"([\w -]+?) ([\w-]+) from (?:this |the )?(?:csv|table|tsv)", instruction, re.I)
    if lookup:
        labels = [h.replace("_", " ") for h in headers]
        output, key = [label.casefold().replace("_", " ") for label in lookup.groups()[:2]]
        if key == output or labels.count(key) != 1 or labels.count(output) != 1:
            raise ValueError("Supply distinct and unambiguous lookup columns.")
        matches = [row[labels.index(output)] for row in table if row[labels.index(key)] == lookup[3]]
        if len(matches) != 1:
            raise ValueError("Expected exactly one matching row.")
        return _verdict([(1, result.strip() == matches[0], f"expected {matches[0]}")],
                        "lookup matches the selected row")
    if (total := _column_total(command, headers, table, result)) is not None:
        return total
    earliest = re.fullmatch(
        r"which ([\w -]+?) (?:(?:leaves|departs) (?:first|earliest)|has the earliest departure(?: time)?)\?"
        r"(?: (?:give|return|provide|output|answer with) (?:(?:only|just) )?(?:its|the) name(?: only)?)?", command)
    if earliest:
        names = [i for i, h in enumerate(headers) if h in ("name", earliest[1], earliest[1] + " name")]
        departures = [i for i, h in enumerate(headers) if re.fullmatch(
            r"(?:departure(?: time)?|leaves|departs)(?: today)?(?: \((?:utc|gmt|local)\))?", h)]
        if len(headers) != 2 or len(names) != 1 or len(departures) != 1 or names == departures:
            raise ValueError("Supply a name and a departure time on a common day and clock.")
        times = []
        for row in table:
            value = row[departures[0]].replace(" ", "")
            if not re.fullmatch(_CLOCK, value, re.I) or row[names[0]].casefold() in ("?", "-", "n/a", "unknown", "tbd"):
                raise ValueError("Each departure needs a name and a valid clock time.")
            pattern = ("%I:%M%p" if ":" in value else "%I%p") if value[-1].isalpha() else "%H:%M"
            times.append(datetime.strptime(value, pattern).time())
        first = min(times)
        if times.count(first) != 1:
            raise ValueError("Multiple departures share the earliest time.")
        expected = table[times.index(first)][names[0]]
        return _verdict([(1, result.strip().casefold() == expected.casefold(), f"expected {expected} at {first:%H:%M}")],
                        "earliest departure checks passed")

    # Remove only recognized output and order directives. The remaining query must match in full.
    directive = re.compile(r"\b(?:as (?:a )?)?(comma|semicolon|newline|space)[- ]separated"
                           r"(?: list(?! of))?\b|(?:and )?separated by (commas|semicolons|newlines|spaces)\b")
    formats = list(directive.finditer(command))
    if len(formats) != 1:
        return None
    format_name = formats[0][1] or formats[0][2].removesuffix("s")
    delimiter = {"comma": ",", "semicolon": ";", "newline": "\n", "space": " "}[format_name]
    command = directive.sub("", command)
    order = re.compile(r"\b(?:and )?(?:sorted |ordered |sort (?:them |the results )?)?(?:in )?"
                       r"(?:(ascending|descending)(?: (numeric(?:al)?|alphabetical))?(?: order)?"
                       r"|(alphabetical order|alphabetically)|(?:from )?"
                       rf"({_ORDER_SPAN}))\b")
    orders = list(order.finditer(command))
    if len(orders) != 1:
        return None
    direction, kind, alphabetical, span = orders[0].groups()
    reverse = (direction or span) in _DESCENDING
    command = " ".join(order.sub("", command).split()).rstrip(" ,.;")
    command = re.sub(r"^(?:for|from|using) [\w'’ -]*\b(?:sheet|table|list|records|log|roster|report)"
                     r"(?: below)?,? ", "", command)
    query = re.fullmatch(
        r"(?:please )?(?:list|return|give(?: me)?|output|provide|extract|show) (?:only )?(?:a |the )?"
        r"(?:list of )?(?:all )?(?:the )?([\w -]+?) (?:(?:for|of) (?:all )?(?:rows|records|entries) )?"
        r"(marked|with|where|whose|having|that are) (.+?)(?:[, ]*[.;] "
        r"(?:return|output|give|provide) (?:only )?(?:the )?([\w -]+))?", command)
    if not query:
        raise ValueError("Specify one projected field, filter, order and separator.")
    field, relation, condition, repeated = query.groups()

    selected = _column(headers, field)
    if repeated and repeated not in ("them", "results", "values") and _column(headers, repeated) != selected:
        raise ValueError("Conflicting output columns.")
    expected = [row[selected] for row in _filtered_rows(headers, table, relation, condition)]
    if not expected or len({row[selected] for row in table}) != len(table):
        raise ValueError("No matching rows or ambiguous repeated identifiers.")
    numeric = all(re.fullmatch(r"-?\d+(?:\.\d+)?", s) for s in expected)
    if (span or kind and kind.startswith("numeric")) and not numeric:
        raise ValueError("Numeric order requires numeric cells.")
    key = Decimal if numeric and not alphabetical and kind != "alphabetical" else str.casefold
    if len(set(map(key, expected))) != len(expected):
        raise ValueError("Specify a tie break for equal sort keys.")
    expected.sort(key=key, reverse=reverse)
    actual = [s.strip() for s in result.strip().split(delimiter)]
    if any(delimiter in s for s in expected):
        raise ValueError("A selected value contains the requested separator.")
    overlap = bool(set(actual) & set(expected))
    if not overlap and all(" " not in s for s in expected):
        overlap = sorted(re.split(r"[,;\s]+", result.strip())) == sorted(expected)
    problem = "incorrect order" if sorted(actual) == sorted(expected) else f"expected {delimiter.join(expected)[:150]}"
    return _verdict([(1, overlap, "no matching values"), (1, actual == expected, problem)],
                    f"selection checks passed for {len(expected)} rows")


def _record_requirements(task):
    # Compare a labelled identifier with the literal source, independently of the answer.
    extract = re.fullmatch(
        r"(?:return|extract|give|output) (?:only|just) (?:the )?([\w-]+) (?:number|id|reference|code) "
        r'from (?:this |the )?(?:message|record|note|text|email|source):\s*"([^"]+)"\.?', task, re.I)
    if extract:
        label = re.escape(extract[1])
        ids = re.findall(rf"\b{label}\b(?: (?:number|id|reference|code))?(?:\s*[:#=]\s*| +)"
                         r"(?=[\w-]*\d)([\w-]+)(?=$|[,.!?;](?:\s|$)|\s)", extract[2], re.I)
        if len(ids) != 1 or re.search(r"\b(?:not|wrong|ignore|invalid|instead|obsolete)\b", extract[2], re.I):
            raise ValueError("Need one unambiguous labelled identifier.")
        return "plain text", [("literal", "return exactly", ids[0])]
    # Resolve exact-key requests against an inline, labelled record of codes.
    inline = re.fullmatch(
        r'((?:return|give|output|produce) (?:a )?JSON(?: object)? with (?:exactly|only) (?:the )?'
        r'(?:keys|fields) [\w ,"\x60-]+?) from (?:this |the )?(?:[a-z]+ )?(?:note|record|report|source|input):\s*(.+)',
        task.removesuffix("."), re.I)
    if inline:
        _, rules = _requirements(inline[1])
        keys = rules[0][1]
        if len({key.casefold() for key in keys}) != len(keys):
            raise ValueError("Use distinct requested field names.")
        values = {}
        for item in re.split(r"\s*[,;]\s*", inline[2]):
            field = re.fullmatch(r"([\w-]+):\s*([\w.-]+(?: [\w.-]+)*)", item)
            if not field or field[1].casefold() in values:
                raise ValueError("Supply a unique labelled value per record field.")
            values[field[1].casefold()] = field[2]
        for key in keys:
            value = values.get(key.casefold(), "")
            if not re.fullmatch(r"(?=[\w-]*[a-zA-Z])(?=[\w-]*[0-9])[\w-]+", value):
                raise ValueError("Each requested field needs an explicit alphanumeric code.")
            rules.append(("equal", key, value))
        return "json object", rules
    # Use the requested field order, even if the source lists the facts differently.
    projection = re.fullmatch(
        r"(?:(?:[a-z]+ )?(?:note|record|report)|source|input):\s*([^.]+)\.\s*"
        r'(?:return|output|give) only (?:a )?JSON(?: object)? with keys "([\w-]+)" and "([\w-]+)" '
        r'holding (?:the )?([a-z]+ (?:ID|city)) and (?:the )?([a-z]+ (?:ID|city))\.?', task, re.I)
    if projection:
        source, first, second, left, right = projection.groups()
        labels = [left.casefold(), right.casefold()]
        if first == second or len(set(labels)) != 2:
            raise ValueError("Use distinct keys and source fields.")
        values = {}
        for pair in re.split(r"\s*,\s*", source):
            item = re.fullmatch(r"([a-z]+) (.+)", pair, re.I)
            if not item or item[1].casefold() in values:
                raise ValueError("Supply unique labelled record fields.")
            field, value = item[1].casefold(), item[2]
            if field + " id" in labels:
                match = re.fullmatch(r"(?:ID )?((?=[\w-]*\d)[\w-]+)", value, re.I)
                if not match:
                    raise ValueError("Expected one labelled identifier.")
                values[field] = match[1]
            elif field + " city" in labels and field in {"destination", "origin", "departure", "arrival"}:
                values[field] = _place(re.sub("^city ", "", value, flags=re.I))
            elif field == "carrier" and re.fullmatch(r"[\w-]+", value):
                values[field] = value
            else:
                raise ValueError("Unsupported or ambiguous source field.")
        names = [label.split()[0] for label in labels]
        if len(set(names)) != 2 or "carrier" in names or not set(names) <= values.keys():
            raise ValueError("Need both requested fields in the record.")
        return "json object", [("fields", [first, second], True), ("equal", first, values[names[0]]),
                               ("equal", second, values[names[1]])]
    # Bind the two facts to their named output fields, in addition to checking the types.
    note = re.fullmatch(r"(?:(?:[a-z]+ )?(?:note|record|report)|source|input):\s*"
                        r"([a-z]+) (?:ID )?([\w-]+) (?:has|contains|includes) (\d{1,18}) ([a-z]+)"
                        r"\.\s*(.+)", task, re.I | re.S)
    if not note:
        return _requirements(task)
    mode, rules = _requirements(note[5])
    names = [r[1] for r in rules if r[0] == "fields"]
    identifier = note[1].lower() + "_id"
    quantity = note[4].lower()
    if mode not in ("json","json object") or len(names) != 1 or set(names[0]) != {identifier, quantity}:
        raise ValueError("Supply an object with fields matching the record identifier and count.")
    types = {r[1]: r[2] for r in rules if r[0] == "type"}
    if types.get(quantity) not in {"integer", "number", "non-negative integer", "positive integer"}:
        raise ValueError("Supply a numeric field for the record count.")
    if types.get(identifier) in {"string", "non-empty string"}:
        expected_id = note[2]
    elif types.get(identifier) == "integer" and re.fullmatch(r"0|[1-9][0-9]*", note[2]):
        expected_id = Decimal(note[2])
    else:
        raise ValueError("Specify a compatible string or integer identifier.")
    rules.extend([("equal", identifier, expected_id), ("equal", quantity, Decimal(note[3]))])
    return "json object", rules


_CLOCK = r"\b(?:(?:0?[1-9]|1[0-2])(?::[0-5]\d)?\s*[ap]m|(?:[01]?\d|2[0-3]):[0-5]\d)\b"
_DAY = r"\b(?:today|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b"
_DATE = r"\b(?:\d{1,2} [a-zA-Z]{3,9} \d{4}|\d{4}-\d{2}-\d{2})\b"
_AMOUNT = r"\b([A-Z]{3})\s*(\d{1,12}(?:\.\d{1,2})?)\b(?![.,]\d)"


def _reminder_fields(task):
    prefix = r"(?:please )?(?:write|draft|compose|prepare) (?:a )?(?:one|single)[- ]sentence "
    reference = re.fullmatch(r"for (booking|order|reservation) ([\w-]+), (.+?)\. "
                             r"(?:include|mention|state) (?:the )?\1 (?:reference|number|id)\.?", task, re.I)
    meeting = re.fullmatch(
        prefix + r"(?:meeting )?reminder (?:for|to) (?:the )?([\w'-]+(?: [\w'-]+){0,5})(?: that |[.:] )"
        r"(?:(?:the|our|their|your) )?(?:next )?(meeting|(?:[\w-]+ ){0,3}(?:class|session|workshop)) "
        r"(?:is(?: scheduled for)?|will be|takes place|starts) (.+?)\.?",
        " ".join((reference[3] if reference else task).split()), re.I)
    if meeting:
        name, event, schedule = meeting.groups()
        when = rf"(?:{_DAY}|{_DATE})"
        clock = _CLOCK + r"(?: UTC| GMT)?"
        days, times = re.findall(when, schedule, re.I), re.findall(clock, schedule, re.I)
        remainder = re.sub(r"\b(?:on |this )?" + when + r"|\b(?:at )?" + clock, "", schedule, flags=re.I)
        location = re.fullmatch(r"(?:in|at) (?:the )?([\w' -]+)", " ".join(remainder.replace(",", " ").split()), re.I)
        if (len(days) != 1 or len(times) != 1 or not location or
                re.search(r"\b(?:or|and|not|if|except|instead|before|after|at|in|on|with)\b", location[1], re.I)):
            raise ValueError("Supply one unambiguous meeting day, time and venue.")
        kind = "date" if re.fullmatch(_DATE, days[0]) else "day"
        fields = {"place": location[1], "time": times[0], kind: days[0]}
        if reference:
            fields["reference"] = reference[2]
        return name, fields, None if event.lower() == "meeting" else event

    pickup = re.fullmatch(
        r"(?:write|draft|compose|prepare) (?:a )?(?:short|brief) (?:pickup|collection) reminder for "
        r"(order|booking|reservation) ([\w-]+)\. (?:include|mention|state) (.+?)\.?", task, re.I)
    if pickup:
        fields = {}
        parts = re.split(r",? and |, |; ", pickup[3], flags=re.I)
        for part in parts:
            part = re.sub(r"^(?:the )?(?:(?:pickup|collection) )?", "", part, flags=re.I)
            if re.fullmatch(pickup[1] + r" (?:number|reference|id)", part, re.I):
                fields["reference"] = pickup[2]
            elif date := re.fullmatch(r"date(?: of|:)? (" + _DATE + r")", part, re.I):
                fields["date"] = date[1]
            elif location := re.fullmatch(r"(desk|counter|locker|gate|room)(?: number)? ([\w-]+)", part, re.I):
                fields["place"] = location[1] + " " + location[2]
            else:
                raise ValueError("Expected an explicit reference, date and numbered pickup location.")
        if len(fields) != 3 or len(parts) != 3:
            raise ValueError("Specify each pickup detail once.")
        return "", fields, None

    request = re.fullmatch(
        prefix + r"(?:([\w-]+) )?(?:reminder|message|note) (?:for|to) ([\w'-]+(?: [\w'-]+)?)"
        r"(?: at ([\w' -]+))?\.\s*"
        r"(?:include|mention|state) (.+?)\.?", task, re.I)
    if not request:
        return None
    event, name, venue, requirements = request.groups()
    fields = {"place": venue} if venue else {}
    labels = set()
    keys = r"(?:date|time|point|place|venue|location|balance|amount due)"
    for part in re.split(r",?\s+and\s+|;\s*|,\s+(?=(?:[\w-]+ ){0,2}" + keys + r"\b)", requirements, flags=re.I):
        field = re.fullmatch(r"(?:(?:the|her|his|their|your) )?(?:([\w-]+) )?(" + keys +
                             r")(?:[:,]\s*| (?:of|is) )(.+)", part, re.I)
        if not field:
            raise ValueError("Supply explicit, labelled reminder details.")
        key = field[2].lower()
        if key in ("point", "venue", "location"):
            key = "place"
        if key == "amount due":
            key = "balance"
        if key in fields:
            raise ValueError("Ambiguous message fields.")
        fields[key] = field[3]
        labels.add((field[1] or "").lower())
    if not {"place", "time"} <= fields.keys() or event and not venue and event.lower() not in labels:
        raise ValueError("Specify the event in a field label and provide one time and place.")
    return name, fields, event


def _reminder(task, result):
    """Check explicit fields of a short message, without inferring a schedule."""
    request = _reminder_fields(task)
    if not request:
        return None
    name, fields, event = request
    place, time, day = fields["place"], fields.get("time", "").removesuffix(" local time"), fields.get("day")
    if not re.fullmatch(r"[\w'-]+(?: [\w'-]+){0,5}", place) or time and not re.fullmatch(_CLOCK + r"(?: UTC| GMT)?", time, re.I):
        raise ValueError("Use a literal place and clock time.")
    body = " ".join(result.split())
    if time and time != fields["time"] and re.search(r"\b(?:UTC|GMT|[A-Z]{1,3}[DS]T)\b", body):
        raise ValueError("Cannot compare a stated time zone with unspecified local time.")
    times = re.findall(_CLOCK + r"(?: UTC| GMT)?", body, re.I)
    days = re.findall(_DAY, body, re.I) if day else []
    if len(times) > 1 or len(days) > 1 or re.search(
            r"\b(?:not|no|never|instead|or|except|cancelled|canceled|moved|rescheduled|postponed|unless|if)\b|n['’]t\b", body, re.I):
        raise ValueError("Cannot infer which conflicting or negated details apply.")
    if day and not event and (not re.search(r"\b(?:meet|meets|meeting|join|gather|see you)\b", body, re.I)
                or re.search(r"\b(?:next|last|previous|following) " + _DAY + r"|\b(?:might|maybe|possibly)\b|\?", body, re.I)):
        raise ValueError("Expected a definite meeting reminder without an ambiguous date.")
    audience = (r"\b" + re.escape(name) + r"\b" if day else
                r"^(?:(?:hi|hello|dear|hey)[, ]+)?" + re.escape(name) + r"\s*[,!:]")
    location = r"(?:^|[,;:] |\b(?:at|to|in|by) (?:the )?)" + re.escape(place) + r"(?=$|[,;:.!?]| (?:at|by|on|for|to|this)\b)"

    def clock_value(value):
        return re.sub(r":00(?=[ap]m)", "", value.lower().replace(" ", "").lstrip("0"))

    if name:
        checks = [
            (1, bool(re.fullmatch(r"[^.!?]+[.!?]", re.sub(r"(?<=\d)\.(?=\d)", "", body))), "expected one punctuated sentence"),
            (1, bool(re.search(audience, body, re.I)), f"expected addressee {name}"),
            (1, bool(re.search(location, body, re.I)), f"expected place {place}"),
            (1, bool(times) and clock_value(times[0]) == clock_value(time), f"expected time {time}"),
        ]
    else:
        numbered = re.escape(place).replace(r"\ ", r"(?: number)? ")
        checks = [(1, bool(re.search(r"\b" + numbered + r"\b", body, re.I)), f"expected {place}")]
    if "reference" in fields:
        token = r"(?<![\w-])" + re.escape(fields["reference"]) + r"(?![\w-])"
        checks.append((1, bool(re.search(token, body)), f"expected reference {fields['reference']}"))
    if day:
        checks.append((1, bool(days) and days[0].lower() == day.lower(), f"expected day {day}"))
    if "date" in fields:
        def calendar_date(value):
            return datetime.strptime(value, "%Y-%m-%d" if "-" in value else "%d %B %Y").date()
        expected = calendar_date(fields["date"])
        dates = re.findall(_DATE, body)
        if len(dates) > 1:
            raise ValueError("Cannot resolve multiple reminder dates.")
        checks.append((1, bool(dates) and calendar_date(dates[0]) == expected, f"expected date {expected}"))
    if "balance" in fields:
        amount = re.fullmatch(_AMOUNT, fields["balance"])
        amounts = re.findall(_AMOUNT, body)
        if not amount or len(amounts) > 1 or re.search(r"\b(?:paid|settled|waived)\b", body, re.I):
            raise ValueError("Supply a single currency and balance.")
        correct = (bool(amounts) and amounts[0][0] == amount[1] and Decimal(amounts[0][1]) == Decimal(amount[2])
                   and bool(re.search(r"\b(?:balance|owe|due|pay|outstanding)\b", body, re.I)))
        checks.append((1, correct, f"expected balance {fields['balance']}"))
    if event:
        cue = r"(?:pick[ -]?up|collect|collection)" if event.lower() in ("pickup", "collection") else re.escape(event)
        checks.append((1, bool(re.search(r"\b" + cue + r"\b", body, re.I)), f"expected event {event}"))
    return _verdict(checks, f"message checks passed for {name}, {place}, {time}" if name else "pickup checks passed")


def _message_details(task, result):
    """Score separate, explicit requests in a short message, preserving each as one check."""
    request = re.fullmatch(
        r"(?:please )?(?:write|draft|compose|prepare) (?:a )?(?:(short|brief|one[- ]sentence|single[- ]sentence) )?"
        r"(?:reminder|message|text|note|email|notice) (?:to (?:tell|inform|remind) ([\w'-]+) (?:that |to )?"
        r"|(?:for|to) ([\w' -]+)[.:]\s*)(.+)", " ".join(task.split()), re.I)
    if not request:
        return None
    style, recipient, audience, instructions = request.groups()
    count = re.match(r"(?:(?:include|mention|cover) )?(" + _NUMBER +
                     r") (?:equally important )?(?:details|points|items|requirements)[.:]\s*", instructions, re.I)
    if count:
        instructions = instructions[count.end():]
        count = int(count[1]) if count[1].isdigit() else _WORDS.index(count[1].lower()) + 1
    verbs = r"(?:(?:tell|ask|remind|inform) (?:them|everyone|people|attendees)|include|mention|state|say)"
    parts = re.split(r"[.;]\s+|,? and (?=" + verbs + r"\b)", instructions.rstrip("."), flags=re.I)
    if count == 2 and len(parts) == 1:
        parts = re.split(r",? and ", parts[0], flags=re.I)
    if len(parts) < 2:
        return None
    if count is not None and len(parts) != count:
        raise ValueError("The number of separate requests is unclear.")
    if re.search(r"\b(?:not|no|never|without|instead|except|or|if|unless|may|maybe|optional|might|"
                 r"cancelled|canceled|rescheduled|points?|percent|make it|tone)\b|n['’]t\b|\?", instructions + " " + result, re.I):
        raise ValueError("Cannot infer a conditional, negated or weighted message.")
    body = " ".join(result.casefold().split())
    if audience and (place := re.search(r"\b(?:at|in) (?:the )?([\w -]+)$", audience.casefold())):
        body = re.sub(r"\b" + re.escape(place[1]) + r"['’]s\b", "", body)
    clock = r"\b(0?[1-9]|1[0-2])(?::([0-5]\d))?\s*([ap]m)\b"

    def facts(text):
        text = text.casefold().replace("’", "'").replace("today's", "today")
        times = {(int(h), m or "00", am) for h, m, am in re.findall(clock, text)}
        days = set(re.findall(_DAY, text))
        if len(times) > 1 or len(days) > 1:
            raise ValueError("Ambiguous time or day for message details.")
        text = re.sub(r"\b(?:on |this )?" + _DAY, "", re.sub(r"\b(?:at )?" + clock, "", text))
        text = re.sub(r"\b(?:closing time(?: of)?|closes)\b", "close", text)
        text = re.sub(r"\b(?:opening time(?: of)?|opens)\b", "open", text)
        text = re.sub(r"\bfor collection\b", "to collect", text)
        words = [w for w in re.findall(r"[\w'-]+", text) if w not in
                 {"a", "an", "the", "that", "us", "our", "their", "your", "you", "please"}]
        return " ".join(words), times, days

    actual = [facts(part) for part in re.split(r"[.!;]\s+|,? and ", body)]
    if any(len({value for part in actual for value in part[index]}) > 1 for index in (1, 2)):
        raise ValueError("Multiple times or days require an explicit event association.")
    checks = []
    for i, part in enumerate(parts):
        clause = re.sub(r"^" + verbs + r" (?:to |that )?", "", part, flags=re.I)
        if clause == part and not count and (i or not recipient):
            raise ValueError("Expected independent message instructions.")
        phrase, wanted_times, wanted_days = facts(clause)
        if not phrase and not wanted_times and not wanted_days:
            raise ValueError("Empty message detail.")
        present = any((not phrase or f" {phrase} " in f" {words} ") and wanted_times <= times and wanted_days <= days
                      for words, times, days in actual)
        checks.append((1, present, f"missing or incorrect detail '{clause[:100]}'"))
    if audience and re.fullmatch(r"[A-Z][a-z]+", audience):
        recipient = audience
    if recipient:
        greeting = r"(?:(?:hi|hello|dear|hey)[, ]+)?" + re.escape(recipient.casefold()) + r"\s*[,!:]"
        checks.append((1, bool(re.match(greeting, body)), f"expected recipient {recipient}"))
    if style and style.lower().endswith("sentence"):
        checks.append((1, bool(re.fullmatch(r"[^.!?]+[.!?]", body)), "expected one sentence"))
    return _verdict(checks, "message requirements met")


def _assignment(task, result):
    # This rubric grades the two values in a routing note, not delivery to a remote system.
    source = re.fullmatch(
        r"(?:write|draft|prepare|compose) (?:an? )?(?:(?:routing|handoff|assignment) )?(?:note|message|email) "
        r"for (?:the )?(ticket|case|request|incident|issue|order|task) (?:ID )?([\w-]+) "
        r"(?:assigned|routed|allocated) to (?:the )?([\w-]+(?: [\w-]+){0,3}?)(?: team)?\.\s*"
        r"(?:give|award|allocate) ([^.]+?)(?:\.\s*A score of 1 (?:to|through) (\d{1,4}) is partial)?\.?",
        task, re.I)
    if not source:
        return None
    entity, identifier, team, criteria, upper = source.groups()
    weights = {}
    for clause in re.split(r"\s+and\s+|;\s*", criteria, flags=re.I):
        rule = re.fullmatch(r"(\d{1,4})(?: (?:points?|pts?))? for (?:including|naming|mentioning|stating|identifying) "
                            r"(?:the )?(?:correct )?(?:(?:" + entity + r" )?(ID|identifier|number)|(team|department))", clause, re.I)
        if not rule or not int(rule[1]):
            raise ValueError("Expected a positive point value for each named assignment field.")
        key = "id" if rule[2] else "team"
        if key in weights:
            raise ValueError("Duplicate assignment criterion.")
        weights[key] = int(rule[1])
    if set(weights) != {"id", "team"} or upper and int(upper) != sum(weights.values()) - 1:
        raise ValueError("Require an explicit two-field rubric with full and partial credit.")
    actual = re.fullmatch(
        r"(?:(?:please )?(?:route|assign|send|forward|transfer) )?(?:" + entity + r" )?(?:ID )?([\w-]+) "
        r"(?:(?:is |was )?(?:assigned|routed|sent|forwarded|transferred) )?to (?:the )?"
        r"([\w-]+(?: [\w-]+){0,3}?)(?: team)?[.!]?", result.strip(), re.I)
    if not actual or re.search(r"\b(?:not|instead|or|and|except)\b", team + " " + result, re.I):
        raise ValueError("Supply a single clear routing statement with an identifier and team.")
    return _verdict([(weights["id"], actual[1] == identifier, f"expected {entity} ID {identifier}, got {actual[1]}"),
                     (weights["team"], actual[2].casefold() == team.casefold(), f"expected team {team}, got {actual[2]}")],
                    "rubric points earned for the ID and team")


def solve(task=None, result=None, **extra):
    if extra or not isinstance(task, str) or not task.strip() or len(task) > 4096 or not isinstance(result, str):
        raise ValueError("Supply an explicit task and its result.")
    task = task.strip()
    schema = re.fullmatch(r"(?:(?:(?:return (?:valid )?json (?:matching|conforming to)|"
                          r"(?:validate|check|score) (?:the (?:result|output) )?against) )?"
                          r"(?:this |the |the following |required )?(?:json )?schema\s*:\s*)?"
                          r"(\{.*\})", task, re.I | re.S)
    if schema:
        return _json_task(schema[1], result, schema[1] == task)
    if (counts := _count_summary(task, result)) is not None:
        return counts
    if (change := _percentage_change(task, result)) is not None:
        return change
    if (summary := _numeric_summary(task, result)) is not None:
        return summary
    if (closing := _closing_count(task, result)) is not None:
        return closing
    alphabetic = re.fullmatch(
        r"(?:return|give|sort|list|output|write) (?:these |the |the following )?[a-z]+ "
        r"in (reverse )?alphabetical order(?: as a comma[- ]separated list|,? separated by commas)"
        r":\s*(.+?)\.?", task, re.I)
    if alphabetic:
        labels = [item.strip() for item in alphabetic[2].split(",")]
        if len(labels) < 2 or not all(re.fullmatch(r"[A-Za-z]+(?:[ '-][A-Za-z]+)*", item) for item in labels):
            raise ValueError("Need a list of unambiguous alphabetic labels.")
        if len(set(labels)) != len({item.casefold() for item in labels}):
            raise ValueError("Need a tie-break rule for different spellings of the same label.")
        expected = sorted(labels, key=str.casefold, reverse=bool(alphabetic[1]))
        actual = [item.strip() for item in result.split(",")]
        return _verdict([(1, actual == expected, "expected " + ", ".join(expected))],
                        "comma-separated labels and order match")
    ordered = re.fullmatch(r"(?:return|give|list|output|write|sort) (?:these |the |the following )?"
                           r"(numbers|integers|values) (?:in |from )?(ascending|descending|" + _ORDER_SPAN + r")"
                           r"(?: order)?(,? (?:separated by commas|comma[- ]separated))?:\s*(.+?)\.?", task, re.I)
    if ordered:
        if ordered[3] and result.strip().startswith("["):
            return dict(verdict="fails", score=0, reason="A plain comma-separated list was required.")
        task = f"sort {ordered[1]} in {ordered[2]} order: {ordered[4]}"
    if re.match(r"(?:sort |remove duplicates )", task, re.I):
        try:
            return _transform(task.removesuffix("."), result)
        except (InvalidOperation, RecursionError) as exc:
            raise ValueError("Invalid numeric list.") from exc
    weighted = re.match(r"rubric:\s*", task, re.I)
    if weighted:
        task, weights = _rubric(task[weighted.end():])
    elif (reminder := _reminder(task, result)) is not None:
        return reminder
    elif (message := _message_details(task, result)) is not None:
        return message
    elif (assignment := _assignment(task, result)) is not None:
        return assignment
    elif (weight := _total_weight(task, result)) is not None:
        return weight
    elif (capacity := _capacity(task, result)) is not None:
        return capacity
    elif (selection := _selection(task, result)) is not None:
        return selection
    mode, rules = _record_requirements(task)
    size = len(rules) + int(mode != "plain text")
    if not weighted:
        weights = [1] * size
    if len(weights) != size:
        raise ValueError("Provide exactly one rule per weight.")
    try:
        fields, rows = _parse(mode, result)
    except (ValueError, csv.Error, RecursionError, InvalidOperation) as exc:
        return dict(verdict="fails", score=0, reason=f"Invalid {mode} output. {exc}")
    checks = [(True, "format")] if mode != "plain text" else []
    checks.extend(_check(rule, mode, result, fields, rows) for rule in rules)
    return _verdict([(weight, *check) for weight, check in zip(weights, checks)],
                    "rubric points earned" if weighted else f"{mode} checks passed")
