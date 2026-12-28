"""Full-call protocol for the original and transfer families."""
from hashlib import sha256
import gc
import re

STAGES = ("original", "transfer")
KINDS = dict(original=("first", "second", "third", "adverse"), transfer=("ordinary", "adverse"))
BASE = ("direct", "strong", "optimized", "competitor", "improved")
METHODS = dict(original=BASE, transfer=(*BASE, "special"))
GENERATOR = dict(original="program", transfer="application")
OWNER = {**dict.fromkeys(BASE[:3], "program"), "competitor": "rival",
         "improved": "redesign", "special": "application"}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def stamp(value):
    def shape(x, depth):
        need(depth <= 12, "depth")
        if type(x) is tuple:
            for child in x:
                shape(child, depth+1)
        elif type(x) is int:
            need(x.bit_length() <= 256, "integer width")
        elif type(x) is str:
            need(x.isascii(), "text alphabet")
        else:
            need(x is None or type(x) in (bool, bytes), "unsupported type")
    shape(value, 0)
    raw = ascii(value).encode("ascii")
    need(len(raw) <= 1_048_576, "literal limit")
    return raw


def fresh(x, memo):
    key = id(x)
    if key not in memo:
        if type(x) is tuple:
            memo[key] = tuple(fresh(v, memo) for v in x)
        elif type(x) is str:
            memo[key] = x.encode("ascii").decode("ascii")
        elif type(x) is bytes:
            memo[key] = memoryview(x).tobytes()
        else:
            memo[key] = x
    return memo[key]


def schedule(key, n):
    need(n in (5, 6), "number of methods")

    def sort(values, scope):
        return sorted(values, key=lambda x: digest(f"{key}/{scope}/{x}".encode("ascii")))

    base = (0, 1, 4, 2, 3) if n == 5 else (0, 1, 5, 2, 4, 3)
    names = sort(range(n), "labels")
    rows = []
    for k in range(n):
        row = [(x+k) % n for x in base]
        other = row[::-1] if n == 5 else [1-x if x < 2 else x for x in row]
        for order in (row, other):
            rows.append("".join(str(names[i]) for i in order))
    return ["".join(map(str, range(n))), *sort(rows, "orders")]


def reason(stage, exc):
    return stage + "-" + re.sub("[^A-Za-z0-9_]", "-", type(exc).__name__)[:55]


def run(key, payload, names, functions, failures, *, tick=None, full=False):
    """Keep every good prefix. A failed method leaves its remaining positions empty."""
    try:
        original = stamp(payload)
    except (Exception, SystemExit) as exc:
        return dict(error=reason("input", exc))
    expected = None
    held = []
    times = {m: [] for m in names}
    order = schedule(key, len(names))
    bad = dict(failures)
    for step, permutation in enumerate(order if full else order[:1]):
        for index in permutation:
            name = names[int(index)]
            if name in bad:
                continue
            if name != "direct" and expected is None:
                bad[name] = "no-reference@0"
                continue
            function = functions[name]
            arg = fresh(payload, {})
            if tick is not None:
                gc.collect(0)
                start = tick()
            try:
                value = function(arg)
            except (Exception, SystemExit) as exc:
                bad[name] = f"{reason('call', exc)}@{step}"
                need(stamp(arg) == original, "input changed during failure")
                del arg
                continue
            if tick is not None:
                elapsed = tick() - start
                need(type(elapsed) is int and 0 < elapsed < 2**63, "clock reading")
            need(stamp(arg) == original, "input mutation")
            del arg
            try:
                answer = stamp(value)
            except (Exception, SystemExit) as exc:
                bad[name] = f"{reason('output', exc)}@{step}"
            else:
                if expected is None:
                    expected = answer
                if answer != expected:
                    bad[name] = f"mismatch-{digest(answer)}@{step}"
                else:
                    held.append(value)
                    if tick is not None:
                        times[name].append(elapsed)
            del value
    need(stamp(payload) == original, "source mutation")
    need(all(stamp(x) == expected for x in held), "retained reply changed")
    result = dict(input=digest(original), input_bytes=len(original),
                  output=digest(expected) if expected is not None else None,
                  output_bytes=len(expected) if expected is not None else None,
                  order=order, errors=bad)
    if tick is not None:
        result["ns"] = times
    return result


def labels(app, stage):
    value = app.label()
    need(type(value) is tuple and len(value) == len(KINDS[stage]) and
         all(type(x) is str and x.isascii() and x.isprintable() and 1 <= len(x) <= 80 for x in value)
         and (stage == "transfer" or len(set(value)) == 4), "label")
    return list(value)


def evaluate(code, stage, modules, missing, seeds, *, tick=None, full=False):
    need(tick is None or full, "need all calls when recording")
    source = GENERATOR[stage]
    if source in missing:
        return dict(error=missing[source])
    app = modules[source]
    try:
        headings = labels(app, stage)
    except (Exception, SystemExit) as exc:
        return dict(error=reason("labels", exc))
    names = METHODS[stage]
    functions, blocked = {}, {}
    for name in names:
        role = OWNER[name]
        if role in missing:
            blocked[name] = missing[role] + "@0"
            continue
        try:
            fn = getattr(modules[role], name)
            need(callable(fn), "callable")
            functions[name] = fn
        except (Exception, SystemExit) as exc:
            blocked[name] = reason("api", exc) + "@0"
    jobs = {}
    for seed in seeds:
        try:
            values = app.cases(seed)
            need(type(values) is dict and tuple(values) == KINDS[stage] and
                 all(type(k) is str for k in values), "generator keys")
        except (Exception, SystemExit) as exc:
            for kind in KINDS[stage]:
                jobs[f"{code}/{stage}/{kind}/{seed}"] = dict(error=reason("cases", exc))
            continue
        for kind, payload in values.items():
            key = f"{code}/{stage}/{kind}/{seed}"
            jobs[key] = run(key, payload, names, functions, blocked, full=full, tick=tick)
    problems, warnings = [], []
    try:
        need(labels(app, stage) == headings, "labels changed")
    except (Exception, SystemExit) as exc:
        problems.append(reason("late-labels", exc))
    for kind in KINDS[stage]:
        left, right = (jobs[f"{code}/{stage}/{kind}/{s}"] for s in seeds)
        if "input" in left and left["input"] == right.get("input"):
            dest = warnings if stage == "transfer" else problems
            dest.append("repeated-input-" + kind)
    return dict(labels=headings, jobs=jobs, problems=problems, warnings=warnings)


def issues(stage):
    """Compact duplicate setup errors without hiding individual wrong answers."""
    if "error" in stage:
        return [stage["error"]]
    details = list(stage["problems"])
    for key, row in stage["jobs"].items():
        tag = "/".join(key.split("/")[2:])
        if "error" in row:
            details.append(tag + " " + row["error"])
        for name, problem in row.get("errors", {}).items():
            where = "" if problem.startswith(("missing-", "import-", "api-")) else tag + " "
            details.append(where + name + " " + problem)
    return list(dict.fromkeys(details))


def twice(job, name):
    values = sorted(job["ns"][name][1:])
    middle = len(values) // 2
    return values[middle-1] + values[middle]
