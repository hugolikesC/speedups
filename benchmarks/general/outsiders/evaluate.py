"""Full jobs, independent input copies, balanced calls and failure evidence."""

import gc
from hashlib import sha256
from time import perf_counter_ns

KINDS = ("ordinary", "adverse")
METHODS = ("direct", "strong", "optimized", "competitor", "special")
CALLS = 11  # warmup plus ten scored calls


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok, why):
    if not ok:
        raise ValueError(why)


def shape(x, depth=0):
    """Match general/trial.py's restricted literal domain."""
    need(depth <= 12, "depth")
    if type(x) is tuple:
        for value in x:
            shape(value, depth + 1)
    elif type(x) is int:
        need(x.bit_length() <= 256, "integer width")
    elif type(x) is str:
        need(x.isascii(), "ASCII")
    else:
        need(x is None or type(x) in (bool, bytes), "immutable builtins only")


def stamp(x):
    shape(x)
    raw = ascii(x).encode("ascii")
    need(len(raw) <= 1048576, "one MiB per literal")
    return raw


def fresh(value, memo):
    """Preserve explicit aliases inside one call but rebuild tuple and buffer keys."""
    k = id(value)
    if k in memo:
        return memo[k]
    if type(value) is tuple:
        result = tuple(fresh(x, memo) for x in value)
    elif type(value) is bytes:
        result = memoryview(value).tobytes()
    elif type(value) is str:
        result = value.encode("ascii").decode("ascii")
    else:
        result = value
    memo[k] = result
    return result


def schedule(key):
    # Odd-order Williams design. The warmup comes first to establish the reference.
    rows = []
    for i in range(5):
        row = "".join(str((i + d) % 5) for d in (0, 1, 4, 2, 3))
        rows.extend((row, row[::-1]))
    rows.sort(key=lambda row: digest(f"{key}/{row}".encode("ascii")))
    return ["01234", *rows]


def problem(stage, exc):
    name = type(exc).__name__
    return stage + "." + (name if name.isascii() and name.isidentifier() else "Exception")[:48]


def run(key, payload, functions, initial, action):
    """An unavailable method leaves its scheduled slot empty. Never time a substitute."""
    try:
        original = stamp(payload)
    except (Exception, SystemExit) as exc:
        return {"error": problem("input", exc)}
    timed = action == "measure"
    order = schedule(key)
    ns = {m: [] for m in METHODS}
    status = initial.copy()
    expected = None
    held = []
    for step, row in enumerate(order[:1] if action == "check" else order):
        for digit in row:
            name = METHODS[int(digit)]
            if status[name] != "ok":
                continue
            if name != "direct" and expected is None:
                status[name] = "no-reference"
                continue
            fn = functions[name]
            arg = fresh(payload, {})
            try:
                if timed:
                    gc.collect(0)
                    start = perf_counter_ns()
                    answer = fn(arg)
                    elapsed = perf_counter_ns() - start
                else:
                    answer = fn(arg)
            except (Exception, SystemExit) as exc:
                status[name] = f"{problem('call', exc)}@{step}"
                del arg
                continue
            if timed:
                need(elapsed > 0, "clock resolution")
            try:
                raw = stamp(answer)
            except (Exception, SystemExit) as exc:
                status[name] = f"{problem('output', exc)}@{step}"
            else:
                if expected is None:
                    expected = raw
                if raw != expected:
                    status[name] = f"mismatch.{digest(raw)}@{step}"
                else:
                    if timed:
                        ns[name].append(elapsed)
                    held.append(answer)
            need(stamp(arg) == original, "changed input")
            del arg, answer
    need(stamp(payload) == original, "changed payload")
    need(all(stamp(value) == expected for value in held), "changed retained reply")
    evidence = dict(input=digest(original), input_bytes=len(original), order=order,
                    output=digest(expected) if expected is not None else None,
                    output_bytes=len(expected) if expected is not None else None, status=status)
    if timed:
        evidence["ns"] = ns
    return evidence


def evaluate(code, modules, errors, seeds, action):
    """Keep the inventory even when an import, generator or particular method fails."""
    issues = list(errors.values())
    functions, initial = {}, {}
    for m in METHODS:
        role = {"competitor": "rival", "special": "application"}.get(m, "program")
        fn = getattr(modules.get(role), m, None)
        if callable(fn):
            functions[m], initial[m] = fn, "ok"
        else:
            initial[m] = errors.get(role, "undefined-" + m)
            if role not in errors:
                issues.append(initial[m])
    app = modules.get("application")
    headings = []
    if app is not None:
        try:
            labels = app.label()
            need(type(labels) is tuple and len(labels) == 2 and
                 all(type(s) is str and 1 <= len(s) <= 80 and s.isascii() and s.isprintable()
                     for s in labels), "labels")
            headings = list(labels)
        except (Exception, SystemExit) as exc:
            issues.append(problem("labels", exc))
    jobs = {}
    for seed in seeds:
        bad = errors.get("application")
        if not bad:
            try:
                cases = app.cases(seed)
                need(type(cases) is dict and all(type(k) is str for k in cases)
                     and tuple(cases) == KINDS, "ordinary then adverse")
            except (Exception, SystemExit) as exc:
                bad = problem("cases", exc)
        for kind in KINDS:
            name = f"{code}/{kind}/{seed}"
            jobs[name] = ({"error": bad} if bad else
                          run(name, cases[kind], functions, initial, action))
    for kind in KINDS:
        left, right = (jobs[f"{code}/{kind}/{s}"] for s in seeds)
        if "input" in left and left["input"] == right.get("input"):
            issues.append("identical-seeds-" + kind)
    return dict(labels=headings, issues=issues, jobs=jobs)


def durations(row):
    """Validate every time, including the successful prefix of any failed method."""
    times = row["ns"]
    need(type(times) is dict and set(times) == set(METHODS), "clock labels")
    for name in METHODS:
        state = row["status"][name]
        count = CALLS if state == "ok" else int(state.split("@")[-1]) if "@" in state else 0
        values = times[name]
        need(type(values) is list and len(values) == count and
             all(type(n) is int and n > 0 for n in values), "clocks for " + name)
