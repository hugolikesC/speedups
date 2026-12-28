"""Deterministic order design, common costs and untimed solver-call accounting."""
from hashlib import sha256
import gc
import re

import controls
import development
from guards import AtSetting, Invalid, case, need, oracle, same

CODES = tuple(("" if i < 26 else chr(64 + i // 26)) + chr(65 + i % 26) for i in range(99))
POLICIES, APPS = CODES[:27], CODES[27:]
DEV = (*controls.BASE, *POLICIES)
TEST = (*controls.BASE, "Chosen", "Special")
KINDS = ("ordinary", "adverse")
DEV_SEEDS = (5713109, 8326043)


def digest(data):
    return sha256(data).hexdigest()


def stamp(value):
    """Type-framed identity without expanding every occurrence of a long shared string."""
    h = sha256()
    memo = {}
    todo = [value]
    while todo:
        current = todo.pop()
        if type(current) is tuple:
            h.update(b"(" + len(current).to_bytes(8, "big"))
            todo.extend(reversed(current))
        elif type(current) is int:
            h.update(b"i" + current.to_bytes(8, "big", signed=True))
        elif type(current) in (bytes, str):
            key = id(current)
            if key not in memo:
                if type(current) is bytes:
                    memo[key] = b"b" + sha256(current).digest()
                else:
                    memo[key] = b"s" + sha256(current.encode("utf-8", "surrogatepass")).digest()
            h.update(memo[key])
        else:
            h.update(b"n" if current is None else b"t" if current else b"f")
    return h.hexdigest()


def permuted(sequence, key):
    return sorted(sequence, key=lambda i: digest(f"{key}/{i}".encode("ascii")))


def orders(development_phase, position, key):
    """Indices in method order. Row zero is the excluded warmup."""
    n = len(DEV if development_phase else TEST)
    base = [0] + [(-i//2 if i % 2 == 0 else (i+1)//2) % n for i in range(1, n)]
    offsets = range(position, n, 10) if development_phase else range(n)
    labels = permuted(range(n), "development" if development_phase else key)
    rows = []
    for start in offsets:
        row = [labels[(x + start) % n] for x in base]
        rows.extend((row, row[::-1]))
    return [list(range(n)), *permuted(rows, key + "/scored")]


def reason(exc):
    if type(exc) is AtSetting:
        text = f"{exc.i}-{exc.why}"
    elif type(exc) is Invalid:
        text = str(exc)
    else:
        text = type(exc).__name__
    return re.sub("[^A-Za-z0-9-]", "-", text)[:80]


def fresh(value, memo=None):
    """Copy containers outside the clock, preserving sharing within one call."""
    if memo is None:
        memo = {}
    key = id(value)
    if key in memo:
        return memo[key]
    if type(value) is tuple:
        result = tuple(fresh(x, memo) for x in value)
    elif type(value) is str:
        result = value.encode("utf-8", "surrogatepass").decode("utf-8", "surrogatepass")
    elif type(value) is bytes:
        result = memoryview(value).tobytes()
    else:
        result = value
    memo[key] = result
    return result


def solve_stream(app, factory, data, settings):
    """The timed boundary includes creation, all online decisions and local teardown."""
    if factory is None:
        fn = app.specialist(data)
    else:
        fn = factory(app.prepare(data))
    return list(map(fn, settings))


def count_stream(app, factory, data, settings):
    """Re-run the same stream with a counted solver. Never used for timings."""
    solve = app.prepare(data)
    calls = traced = 0

    def counted(arg):
        nonlocal calls, traced
        if type(arg) is int:
            need(0 <= arg <= controls.MAXIMUM, "invalid-solver-setting")
        else:
            need(type(arg) is not bool, "boolean-solver-setting")
        calls += 1
        traced += type(arg) is not int
        return solve(arg)

    return list(map(factory(counted), settings)), [calls, traced]


def compare(answers, expected):
    need(len(answers) == len(expected), "reply-length")
    for i, (a, b) in enumerate(zip(answers, expected)):
        if not same(a, b):
            raise AtSetting(i, "mismatch")


def run_job(app, pair, methods, blocked, schedule, *, full, tick):
    try:
        case(pair)
        data, settings = pair
        input_id = stamp(pair)
        expected = oracle(app, data, settings)
        output_id = stamp(tuple(expected))
    except (Exception, SystemExit) as exc:
        return {"error": "oracle-" + reason(exc)}

    method_names = tuple(methods)
    ns = {m: [] for m in method_names}
    work = {}
    errors = blocked.copy()
    for turn, row in enumerate(schedule if full else schedule[:1]):
        for index in row:
            method = method_names[index]
            if method in errors:
                continue
            args = fresh(pair)
            factory = methods[method]
            if tick is not None:
                gc.collect(0)
                start = tick()
            try:
                answers = solve_stream(app, factory, *args)
            except (Exception, SystemExit) as exc:
                errors[method] = f"call-{reason(exc)}@{turn}"
                del args
                continue
            if tick is not None:
                elapsed = tick() - start
                need(type(elapsed) is int and elapsed > 0, "clock resolution")
            try:
                compare(answers, expected)
                need(same(args, pair), "input-mutated")
            except (Exception, SystemExit) as exc:
                errors[method] = f"answer-{reason(exc)}@{turn}"
            else:
                if tick is not None:
                    ns[method].append(elapsed)
            finally:
                del answers, args
    for method, factory in methods.items():
        if method in errors or method == "Special":
            continue
        try:
            args = fresh(pair)
            answers, counts = count_stream(app, factory, *args)
            compare(answers, expected)
            need(same(args, pair), "input-mutated")
            work[method] = counts
            del answers, args
        except (Exception, SystemExit) as exc:
            errors[method] = f"count-{reason(exc)}@{len(schedule)}"
    need(stamp(pair) == input_id and stamp(tuple(expected)) == output_id, "unexpected mutation")
    result = dict(input=input_id, output=output_id, queries=len(settings),
                  distinct=len(set(settings)), order=schedule, errors=errors, calls=work)
    if tick is not None:
        result["ns"] = ns
    return result


def generate(app, seed, kinds):
    try:
        cases = app.cases(seed)
        second = app.cases(seed)
        for value in (cases, second):
            need(type(value) is dict and all(type(k) is str for k in value)
                 and set(value) == set(kinds), "case-keys")
        return cases, second
    except (Exception, SystemExit) as exc:
        return "cases-" + reason(exc)


def evaluate(code, app, seeds, methods, blocked, *, full=False, tick=None):
    """One entire developer panel or one held application."""
    need(tick is None or full, "timing requires complete schedules")
    dev = code == "development"
    kinds = development.NAMES if dev else KINDS
    if dev:
        label = code
    else:
        try:
            label = app.label()
            need(type(label) is str and len(label) <= 100 and
                 re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", label)
                 and label == app.label(), "application-label")
        except (Exception, SystemExit) as exc:
            return {"error": "label-" + reason(exc)}
    jobs = {}
    for seed in seeds:
        both = generate(app, seed, kinds)
        for kind in kinds:
            key = f"{code}/{kind}/{seed}"
            if type(both) is str:
                jobs[key] = {"error": both}
                continue
            pair = both[0][kind]
            try:
                case(pair)
                case(both[1][kind])
                need(same(pair, both[1][kind]), "different-repeat")
            except (Exception, SystemExit) as exc:
                jobs[key] = {"error": "input-" + reason(exc)}
                continue
            schedule = orders(dev, len(jobs), key)
            jobs[key] = run_job(app, pair, methods, blocked, schedule, full=full, tick=tick)
    for kind in kinds:
        rows = [jobs[f"{code}/{kind}/{seed}"] for seed in seeds]
        if "input" in rows[0] and rows[0]["input"] == rows[1].get("input"):
            for row in rows:
                row["error"] = "identical-seed-input"
    return dict(label=label, jobs=jobs)


def twice(job, name):
    readings = sorted(job["ns"][name][1:])
    i = len(readings) // 2
    return readings[i-1] + readings[i]
