"""Reconcile one signed-off, completed CI record against a pinned patch and required checks."""
import re

EXAMPLE = {"patch": "orchard/cart@73d701e4f0d97d8b694218277736ee7895c4746c; required: build, checkout, refund; "
           "approved CI record: orchard/cart@73d701e4f0d97d8b694218277736ee7895c4746c, release #714, completed failure; "
           "build=success, checkout=success, refund=failure"}
_REV = r"([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)@([a-fA-F0-9]{40}|[a-fA-F0-9]{64})"
_NAME = r"[A-Za-z0-9][A-Za-z0-9._/() +:-]{0,79}"


def _summary(text):
    # Scope abbreviations to an identified PR and an explicitly signed-off run.
    # The returned ref remains abbreviated. No claim about repository-wide uniqueness.
    match = re.fullmatch(
        r"([\w.-]+/[\w.-]+)\s+(?:PR|pull request)\s*#?([1-9]\d{0,11})[, :]+"
        r"(?:commit|revision)\s+([0-9a-f]{7,40}|[0-9a-f]{64})[.;]\s*"
        r"(?:CI|pipeline) run\s*#?([1-9]\d{0,14})\s+(?:finished|completed) (?:on|for) "
        r"(?:that (?:commit|revision)|(?:commit )?([0-9a-f]{40}|[0-9a-f]{64}))[.;]\s*"
        r"(.+?)[.;]\s*(?:(?:the )?(?:release manager|maintainer|reviewer) "
        r"(?:signed off|approved) (?:the |this )?(?:run |CI )?report|(?:CI |run )?report (?:approved|signed off))\.?",
        " ".join(text.split()), re.I)
    if not match:
        raise ValueError("Supply one pinned PR, completed CI run, required outcomes and explicit sign-off.")
    repo, pr, ref, run, full, outcomes = match.groups()
    if full and (not full.lower().startswith(ref.lower()) or (len(ref) >= 40 and len(ref) != len(full))):
        raise ValueError("Run commit conflicts with the requested revision.")
    checks = {}
    for clause in re.split(r",?\s+(?:but|and)\s+(?=(?:the )?required )|;\s*", outcomes, flags=re.I):
        result = re.fullmatch(r"(?:the )?required (.+?) (passed|failed|succeeded)", clause, re.I)
        if not result:
            raise ValueError("Name each required check and its completed result.")
        names = re.sub(r"\s+(?:jobs?|checks?)$", "", result[1], flags=re.I)
        for check in re.split(r",\s*(?:and )?|\s+and\s+", names, flags=re.I):
            key = check.strip().casefold()
            if (not re.fullmatch(_NAME, key) or key in checks or
                    re.search(r"\b(?:not|failed|cancelled|pending|skipped|unknown|except|passed|succeeded|optional|commit|revision|run)\b",key)):
                raise ValueError("Duplicate or inconclusive required check.")
            checks[key] = not result[2].lower().startswith("failed")
    passed = all(checks.values())
    return dict(conclusion="success" if passed else "failure", passed=passed, commit=(full or ref).lower(),
                pipeline=f"CI run #{run}", repository=repo, pull_request=int(pr),
                basis="Required checks in the supplied signed-off run summary")


def solve(patch=None, **extra):
    if extra or not isinstance(patch, str):
        raise ValueError("Supply an approved CI record for one pinned revision.")
    if re.match(r"[\w.-]+/[\w.-]+\s+(?:PR|pull request)\b", patch.strip(), re.I):
        return _summary(patch.strip())
    parts = re.split(r"\s*[;\n]\s*", patch.strip())
    if len(parts) != 4:
        raise ValueError("Supply repository@commit, required checks, approved CI record and named outcomes.")
    target = re.fullmatch(_REV, parts[0])
    required = re.fullmatch(r"required:\s*(.+)", parts[1], re.I)
    run = re.fullmatch(r"approved CI record:\s*" + _REV + r",\s*(" + _NAME +
                       r" #[1-9]\d{0,14}),\s*completed (success|failure)", parts[2], re.I)
    if not target or not required or not run:
        raise ValueError("Use an explicitly approved report for one completed run with a full commit ID.")
    if target[1] != run[1] or target[2].lower() != run[2].lower():
        raise ValueError("The CI record belongs to another repository or revision.")
    names = [s.strip() for s in required[1].split(",")]
    if (len(names) != len(set(names)) or not all(re.fullmatch(_NAME, name) for name in names)):
        raise ValueError("Each required check needs a unique name.")
    results = {}
    for outcome in parts[3].split(","):
        name, _, state = outcome.partition("=")
        name, state = name.strip(), state.strip().lower()
        if name in results or state not in ("pass", "passed", "success", "fail", "failed", "failure"):
            raise ValueError("Missing, duplicate or inconclusive named check.")
        results[name] = state in ("pass", "passed", "success")
    if set(results) != set(names):
        raise ValueError("The report and required check list must cover the same checks.")
    passed = all(results.values())
    conclusion = run[4].lower()
    if passed != (conclusion == "success"):
        raise ValueError("The completed pipeline conclusion conflicts with its checks.")
    return dict(conclusion=conclusion, passed=passed, commit=target[2].lower(), pipeline=run[3])

