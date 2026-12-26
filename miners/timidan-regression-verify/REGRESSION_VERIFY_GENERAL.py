"""Compare supplied completed CI test results, without executing submitted code."""
import csv
import io
import re
import json

EXAMPLE = {"change": "checkout-api 4411 -> 4412: cart.total pass -> pass; card.capture pass -> fail; receipt.print fail -> fail"}
_STATES = {"pass": True, "passed": True, "ok": True, "success": True,
           "fail": False, "failed": False, "failure": False, "error": False}


def _table(data):
    lines = data.splitlines()
    if all(line.strip().startswith("|") and line.strip().endswith("|") for line in lines):
        lines = [line.strip()[1:-1] for line in lines]
        if len(lines) > 1 and all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in lines[1].split("|")):
            lines.pop(1)
        data = "\n".join(lines)
    first = lines[0]
    delimiter = next((d for d in ("|","\t",",",";") if d in first), ",")
    reader = csv.reader(io.StringIO(data), delimiter=delimiter, strict=True)
    header = [x.strip().lower() for x in next(reader, [])]
    if (not header or header[0] not in ("test", "test_name", "case")
            or header[1:] not in (["before","after"], ["baseline","candidate"], ["main","pr"])):
        raise ValueError("Provide a header with named tests and two paired runs.")
    for row in reader:
        if len(row) != 3:
            raise ValueError("Expect one test and two final results per line.")
        yield tuple(x.strip() for x in row)


def _runs(baseline, candidate):
    def run(text):
        states = {}
        text = re.sub(r"\b(passed|failed) (?:twice|on both attempts|on all [1-9]\d* attempts)(?=,| and |$)",
                      r"\1", text, flags=re.I)
        for pair in re.split(r",\s*(?:and )?|(?<=passed) and |(?<=failed) and ", text, flags=re.I):
            if re.match(r"^[\w./-]+\s*[:=]", pair.strip()):
                test, status = re.split(r"[:=]", pair, 1)
                names = [test.strip()]
            else:
                m = re.fullmatch(r"([\w./-]+(?: and [\w./-]+)*):? +(\w+)", pair.strip(), re.I)
                if not m:
                    raise ValueError("Supply named test outcomes for each run.")
                names, status = re.split(" and ", m[1], flags=re.I), m[2]
            for name in names:
                if name in states:
                    raise ValueError("Need a unique outcome per test.")
                states[name] = status.strip()
        return states
    old, new = run(baseline), run(candidate)
    if old.keys() != new.keys():
        raise ValueError("The two runs cover different tests.")
    return [(name, old[name], new[name]) for name in old]


def _lines(data):
    for line in re.split(r"[;\n]", data):
        m = re.fullmatch(r"(.+?)\s*:?\s+(\w+)\s*(?:->|→|to|on (?:main|baseline|master) (?:but|and))"
                         r"\s*(\w+)(?: on (?:the )?(?:pr|branch|candidate))?", line.strip(), re.I)
        if not m:
            raise ValueError("Provide each test name and its before and after results.")
        yield m.groups()


def _object(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate test or comparison fields.")
    return data


def _json_runs(text):
    data = json.loads(text, object_pairs_hook=_object)
    if isinstance(data, list):
        data = {"tests": data}
    if not isinstance(data, dict):
        raise ValueError("Provide one comparison.")
    title = data.pop("change", "Supplied runs")
    if not isinstance(title, str):
        raise ValueError("Expected a change name.")
    for first, second in (("before","after"), ("baseline","candidate"), ("main","pr")):
        if data.keys() == {first, second}:
            old, new = data[first], data[second]
            if not isinstance(old, dict) or not isinstance(new, dict) or old.keys() != new.keys():
                raise ValueError("Each run needs the same named tests.")
            return title, [(name, old[name], new[name]) for name in old]
        if data.keys() == {"tests"} and isinstance(data["tests"], list) and all(
                isinstance(r, dict) and r.keys() == {"test",first,second} for r in data["tests"]):
            return title, [(r["test"], r[first], r[second]) for r in data["tests"]]
    raise ValueError("Compare before and after states by test name.")


def _totals(change):
    """Reason from complete pass/fail counts only when test identity is explicit."""
    if not re.search(r"\b\d+\s+(?:passed|failed)\b",change,re.I):
        return None
    counts = r"(\d{1,8}) passed\s*[,/]\s*(\d{1,8}) failed"
    paired = re.fullmatch(
        rf"(?:[\w./-]{{1,40}}(?: [\w./-]{{1,40}}){{0,5}}[:,]\s*)?(?:same|identical|unchanged) test(?:s| suite| set)"
        rf"[.:;]\s*(?:before|baseline|main)\s*:\s*{counts}[.;\n]\s*"
        rf"(?:after|candidate|pr)\s*:\s*{counts}\.?",change,re.I)
    if not paired:
        # A count is not a test name. Matching totals need not refer to the same failures.
        if re.search(r"\b\d+\s+passed\s*[,/]\s*\d+\s+failed\b",change,re.I):
            raise ValueError("Aggregate CI counts need two complete results for an explicitly unchanged test set.")
        return None
    old_pass,old_fail,new_pass,new_fail = map(int,paired.groups())
    if not old_pass or old_pass+old_fail!=new_pass+new_fail:
        raise ValueError("Compare the same completed test set with at least one previous pass.")
    if 0 < new_fail <= old_fail:
        raise ValueError("Aggregate counts cannot distinguish new failures from existing failures.")
    found = new_fail > old_fail
    summary = (f"At least {new_fail-old_fail} previously passing tests now fail." if found
               else "All tests in the candidate passed.")
    return dict(regression_found=found,verdict="fail" if found else "pass",failing_tests=[],
                summary=summary+f" Only aggregate counts for {old_pass+old_fail} tests were supplied.")


def solve(change=None, **extra):
    if extra or not isinstance(change, str):
        raise ValueError("Provide one CI comparison.")
    change = change.strip()
    if change and not change.startswith(("{","[")) and (counts := _totals(change)):
        return counts
    if re.match(r"^(?:before|baseline|main):", change, re.I):
        change = "Supplied runs: " + change
    title, sep, body = change.partition("\n")
    header = r"(?:\|\s*)?(?:test|test_name|case)\s*[,|;\t]"
    if change.lstrip().startswith(("{","[")):
        title, records = _json_runs(change)
        sep, body = True, change
    elif re.match(header, title, re.I):
        title, records = "Supplied runs", _table(change.strip())
    elif sep and re.match(header, body.strip(), re.I):
        records = _table(body.strip())
    else:
        parts = re.split(r":\s*|\.\s+|\n(?=(?:before|baseline|main):)", change.strip().rstrip("."), maxsplit=1, flags=re.I)
        if len(parts) != 2:
            raise ValueError("Supply the named change followed by paired outcomes.")
        title, body = parts
        sep = True
        body = re.sub(r"^in (?:the )?(?:same )?(?:[\w-]+ )?CI (?:job|run),\s*", "", body, flags=re.I)
        body = re.sub(r"\.\s+no other tests ran$", "", body, flags=re.I)
        runs = re.fullmatch(r"((?:before|baseline|main):\s*|on (?:main|master|baseline), )?([^;\n]+?)"
                            r"( on (?:main|baseline|master))?(?:[;\n]|\.\s)\s*"
                            r"(?:(?:after|candidate|pr):\s*|on (?:the )?(?:pr|branch|candidate), )([^;\n]+)", body, re.I)
        if runs and (runs[1] or runs[3]):
            records = _runs(runs[2], runs[4])
        else:
            records = _lines(body)
    if not sep or not title.strip() or not body.strip():
        raise ValueError("Give the project and change followed by paired test outcomes.")
    seen, regressions, existing, fixed = set(), [], [], []
    try:
        for test, old, new in records:
            if not all(isinstance(v, str) for v in (test, old, new)):
                raise ValueError("Test names and final states must be strings.")
            test = test.strip()
            before, after = _STATES.get(old.lower()), _STATES.get(new.lower())
            if not test or test in seen or before is None or after is None:
                raise ValueError("Missing, repeated, skipped or ambiguous test result.")
            seen.add(test)
            if before and not after:
                regressions.append(test)
            elif not before:
                (fixed if after else existing).append(test)
    except csv.Error as exc:
        raise ValueError("Malformed CI comparison.") from exc
    if len(seen) == len(existing) + len(fixed):
        raise ValueError("No previously passing test was checked.")
    return dict(regression_found=bool(regressions), verdict="fail" if regressions else "pass",
                failing_tests=regressions,
                summary=f"{title.strip()} compared {len(seen)} supplied tests. "
                        f"{len(regressions)} newly failing, {len(existing)} already failing, {len(fixed)} fixed.")

