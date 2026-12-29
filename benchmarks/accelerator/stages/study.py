"""Separate oracle generation and fresh, after-import calls on shuffled raw tuples."""
from contextlib import contextmanager, ExitStack
import gc
from importlib.machinery import ModuleSpec
import marshal
import re
import sys
from types import ModuleType

import protocol as p
from protocol import need

TYPES = dict(int=int, str=str, bytes=bytes)
CALLS = dict(Direct="tuple(map(app.finish, map(app.prepare, items)))",
             Keys="controls.keys(app.prepare, app.finish, items)",
             Author="app.fast(items)",
             Portable="speedups.first.map_stages(app.prepare, app.finish, items)",
             Bundled="speedups.first.map_stages_bundled(app.prepare, app.finish, items)")


def image(raw, label):
    return marshal.dumps(compile(raw, label, "exec", dont_inherit=True))


def source(path, expected):
    raw = path.read_bytes()
    need(p.digest(raw) == expected, "source changed before execution")
    return image(raw, path.name)


@contextmanager
def module(code, name, parent=None):
    """Restore a new code image and globals, preserving relative imports in first.py."""
    need(name not in sys.modules, "module already loaded")
    obj = ModuleType(name)
    obj.__spec__ = ModuleSpec(name, loader=None)
    sys.modules[name] = obj
    if parent is not None:
        parent.first = obj
    try:
        exec(marshal.loads(code), obj.__dict__)
        yield obj
    finally:
        if parent is not None:
            del parent.first
        del sys.modules[name]


def fingerprint(values):
    return p.digest(ascii(values).encode("ascii"))


def indices(code, job):
    """Slot-specific Fisher–Yates shuffle driven by a fixed 32-bit recurrence."""
    token = (p.FORMAT, "shuffle", code, job["seed"], job["n"], job["shape"])
    state = int(p.stamp(token)[:8], 16)
    out = list(range(job["n"]))
    for j in range(len(out)-1, 0, -1):
        state = (1664525 * state + 1013904223) & 0xffffffff
        k = state * (j+1) >> 32
        out[j], out[k] = out[k], out[j]
    return out


def validate(values, n, kind):
    need(type(values) is tuple and len(values) == n and
         all(type(x) is TYPES[kind] for x in values), "size or exact scalar type")
    if kind == "int":
        need(all(0 <= x <= 10**15 for x in values), "integer range")
    else:
        regex = re.compile(r"[ -~]{1,120}" if kind == "str" else rb"[ -~]{1,120}")
        need(all(map(regex.fullmatch, values)), "ASCII or length")


def prepare(code, applications):
    if applications[code] is None:
        return dict(status="missing"), None, None
    stage = "import"
    try:
        codebook = source(p.application(code), applications[code])
        with module(codebook, "_stage_oracle") as app:
            stage = "descriptor"
            label = app.label()
            need(type(label) is str and re.fullmatch("[ -~]{1,60}", label) and "|" not in label
                 and all(callable(getattr(app, name)) for name in ("make", "prepare", "finish", "fast")),
                 "descriptor")
            jobs, cases, seen, prefixes = [], [], set(), {}
            output = None
            for job in p.JOBS:
                seed, n, k = job["seed"], job["n"], job["k"]
                stage = "generate"
                raw = app.make(seed, n, k)
                validate(raw, n, p.RAW[code])
                need(len(set(raw)) == n, "repeated raw values")
                stage = "prepare"
                keys = tuple(map(app.prepare, raw))
                validate(keys, n, p.PREPARED[code])
                prefix = prefixes.get(seed, ())
                shared = min(k, len(prefix))
                need(len(set(keys)) == k and keys[:k] * (n//k) == keys
                     and keys[:shared] == prefix[:shared], "prepared residue property")
                if k > len(prefix):
                    prefixes[seed] = keys[:k]
                stage = "finish"
                replies = tuple(map(app.finish, keys))
                if output is None:
                    output = type(replies[0]).__name__
                validate(replies, n, output)
                stage = "layout"
                positions = indices(code, job)
                batch, prepared, expected = (tuple(map(v.__getitem__, positions))
                                             for v in (raw, keys, replies))
                identity = fingerprint(batch)
                need(identity not in seen, "duplicate complete job")
                seen.add(identity)
                jobs.append(dict(job, input=identity, prepared=fingerprint(prepared),
                                 answer=fingerprint(expected)))
                cases.append((batch, expected))
            return dict(status="ok", label=label, output=output, jobs=jobs), codebook, cases
    except (Exception, SystemExit):
        return dict(status="failed", stage=stage), None, None


def registration(applications):
    records = {}
    for code in p.CODES:
        records[code] = prepare(code, applications)[0]
        if records[code]["status"] != "ok":
            print(code, records[code], flush=True)
    return records


def fresh(items):
    """Rebuild without using equality or hashes of the new text and bytes."""
    if type(items[0]) is str:
        decoded = map(bytes.decode, map(str.encode, items))
        # The usual decode can return a prehashed singleton for a single character.
        return tuple("".join((s, "")) if len(s) == 1 else s for s in decoded)
    if type(items[0]) is bytes:
        copied = map(bytes, map(bytearray, items))
        return tuple(b"".join((s, b"")) if len(s) == 1 else s for s in copied)
    return tuple(x+0 for x in items)


def separate(original, copies):
    need(all(items is not original for items in copies) and len({id(t) for t in copies}) == len(copies),
         "input tuple reused")
    if type(original[0]) in (str, bytes):
        seen = set(map(id, original))
        for batch in copies:
            for item in batch:
                identity = id(item)
                need(identity not in seen, "input string or bytes reused")
                seen.add(identity)


def helpers(first, controls):
    launchers = {name: image("def run(app, controls, speedups, items):\n    return " + expr,
                             "<stage caller>") for name, expr in CALLS.items()}
    return first, controls, launchers


def invoke(name, app_code, package, aux, batch, original, expected, tick):
    first, controls, launchers = aux
    with ExitStack() as scope:
        try:
            app = scope.enter_context(module(app_code, "_stage_app"))
            scope.enter_context(module(first, "speedups.first", package))
            methods = scope.enter_context(module(controls, "_stage_controls"))
            launch = scope.enter_context(module(launchers[name], "_stage_caller"))
        except (Exception, SystemExit):
            return "import"
        run = launch.run
        gc.collect(0)
        start = tick() if tick is not None else None
        try:
            answer = run(app, methods, package, batch)
        except (Exception, SystemExit):
            return "raised"
        elapsed = tick() - start if tick is not None else 1
    need(type(elapsed) is int and 0 < elapsed < 2**63, "clock resolution or reversal")
    if any(type(x) is not type(original[0]) for x in batch) or batch != original:
        return "changed"
    if (type(answer) is not tuple or len(answer) != len(expected) or
            any(type(x) is not type(expected[0]) for x in answer) or answer != expected):
        return "wrong"
    return elapsed


def trial(code, app_code, package, aux, case, job, build, tick=None):
    original, expected = case
    order = p.order(code, job, build)
    ns, copies = [], []
    for name in order:
        batch = fresh(original)
        copies.append(batch)
        ns.append(invoke(name, app_code, package, aux, batch, original, expected, tick))
    separate(original, copies)
    return dict({k: job[k] for k in p.IDENTITY}, order=order, ns=ns)


def run(pin, package, aux, build, codes, tick=None):
    entries = {}
    for index, code in enumerate(codes):
        registered = pin["entries"][code]
        if registered["status"] != "ok":
            entries[code] = dict(status="skipped")
            continue
        current, app_code, cases = prepare(code, pin["applications"])
        if p.wire(registered) != p.wire(current):
            entries[code] = dict(status="drift")
            print(code, "registration drift", file=sys.stderr)
            continue
        rows = []
        for case, job in zip(cases, current["jobs"], strict=True):
            row = trial(code, app_code, package, aux, case, job, build, tick)
            for name, t in zip(row["order"], row["ns"]):
                if type(t) is str:
                    print(code, len(rows), name, t, file=sys.stderr)
            rows.append(row)
        entries[code] = dict(status="checked", rows=rows)
        if (index+1) % 11 == 0:
            print("Checked through", code, file=sys.stderr, flush=True)
    return entries


def replay(previous, entries):
    for code, prior in previous["entries"].items():
        if prior["status"] == "checked":
            prior = dict(status="checked", rows=[
                dict(row, ns=[1 if type(t) is int else t for t in row["ns"]])
                for row in prior["rows"]])
        need(p.wire(entries[code]) == p.wire(prior), "changed outcome for " + code)
