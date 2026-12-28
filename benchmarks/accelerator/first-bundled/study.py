"""Generate oracle answers separately from the first call of each fresh method."""
from contextlib import contextmanager, ExitStack
import gc
from importlib.machinery import ModuleSpec
import marshal
from random import Random
import re
import sys
from types import ModuleType

import protocol as p
from protocol import need

TYPES = dict(int=int, str=str, bytes=bytes)
CALLS = dict(Direct="controls.direct(app.convert, items)",
             Keys="controls.keys(app.convert, items)",
             Author="app.fast(items)",
             Portable="speedups.first.map_once(app.convert, items)",
             Bundled="speedups.first.map_bundled(app.convert, items)")


def image(raw, label):
    return marshal.dumps(compile(raw, label, "exec", dont_inherit=True))


def source(path, expected):
    raw = path.read_bytes()
    need(p.digest(raw) == expected, "source changed before execution")
    return image(raw, str(path))


@contextmanager
def module(code, name, parent=None):
    """Load fresh code and globals. Preserve package-relative imports in first.py."""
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


def pool(app, seed, kind):
    values = app.unique(seed, 8192)
    need(type(values) is tuple and len(values) == 8192 and
         all(type(x) is TYPES[kind] for x in values) and len(set(values)) == 8192,
         "invalid distinct pool")
    if kind == "int":
        need(all(0 <= x <= 10**12 for x in values), "integer input")
    elif kind == "str":
        bad = re.compile(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff]")
        need(all(1 <= len(x) <= 96 and not bad.search(x) for x in values), "text input")
    else:
        need(all(map(re.compile(rb"[ -~]{1,96}").fullmatch, values)), "bytes input")
    return values


def oracle(app, items, output):
    results = tuple(app.convert(item) for item in items)
    cls = type(results[0])
    need(cls in TYPES.values() and all(type(x) is cls for x in results) and
         output in (None, cls.__name__), "inconsistent output type")
    if cls is int:
        need(all(abs(x) < 2**62 for x in results), "integer answer")
    else:
        need(all(len(x) <= 128 for x in results), "large answer")
    return results


def layouts(code, seed, size):
    key = p.digest(f"{p.FORMAT}/pool/{code}/{seed}/{size}".encode("ascii"))
    rng = Random(int(key, 16))
    indices = list(range(8192))
    rng.shuffle(indices)
    count = max(1, size//16)
    repeat = indices[:count] * (size//count)
    rng.shuffle(repeat)
    count = max(1, size//32)
    head = indices[:count] * (size//2//count)
    rng.shuffle(head)
    tail = indices[count:count + size//2]
    return repeat, indices[:size], head + tail, tail + head


def prepare(code, suite):
    path = p.SUITE / "entries" / code / "application.py"
    codebook = source(path, suite["applications"][code])
    stage = "import"
    try:
        with module(codebook, "_map_oracle") as app:
            stage = "descriptor"
            label = app.label()
            need(re.fullmatch(r"[\x20-\x7e]{1,60}", label) and "|" not in label and
                 all(callable(getattr(app, name)) for name in ("unique", "convert", "fast")),
                 "descriptor")
            jobs, cases, seen = [], [], set()
            output = None
            for seed in p.SEEDS:
                stage = "generate"
                items = pool(app, seed, p.KIND[code])
                stage = "convert"
                values = oracle(app, items, output)
                output = type(values[0]).__name__
                stage = "layout"
                for size in p.SIZES:
                    for indices in layouts(code, seed, size):
                        batch = tuple(map(items.__getitem__, indices))
                        expected = tuple(map(values.__getitem__, indices))
                        job = p.JOBS[len(jobs)]
                        key = fingerprint(batch)
                        need(key not in seen and len(batch) == size and len(set(batch)) == job["unique"],
                             "duplicate batch or changed cardinality")
                        seen.add(key)
                        jobs.append(dict(job, input=key, answer=fingerprint(expected)))
                        cases.append((batch, expected))
            return dict(status="ok", label=label, output=output, jobs=jobs), codebook, cases
    except (Exception, SystemExit):
        return dict(status="failed", stage=stage), None, None


def registration(suite):
    records = {}
    for code in p.CODES:
        records[code] = prepare(code, suite)[0]
        if records[code]["status"] != "ok":
            print(code, records[code])
    return records


def fresh(items):
    """Do not hash the supplied copies. Even duplicate strings are rebuilt per position."""
    if type(items[0]) is str:
        return tuple(map(bytes.decode, map(str.encode, items)))
    if type(items[0]) is bytes:
        return tuple(map(bytes, map(bytearray, items)))
    return tuple(n+0 for n in items)


def separate(original, copies):
    need(all(items is not original for items in copies) and len({id(t) for t in copies}) == len(copies),
         "input tuple was reused")
    if type(original[0]) in (str, bytes):
        seen = set(map(id, original))
        for batch in copies:
            for item in batch:
                if len(item) == 1 and (type(item) is bytes or ord(item) < 256):
                    continue  # CPython may intern singleton values.
                identity = id(item)
                need(identity not in seen, "text or bytes input was reused")
                seen.add(identity)


def helpers(first, controls):
    launchers = {name: image("def run(app, controls, speedups, items):\n    return " + expr,
                             "<first batch>") for name, expr in CALLS.items()}
    return first, controls, launchers


def invoke(name, app_code, package, aux, batch, original, expected, tick):
    first, controls, launchers = aux
    with ExitStack() as scope:
        try:
            app = scope.enter_context(module(app_code, "_map_app"))
            scope.enter_context(module(first, "speedups.first", package))
            methods = scope.enter_context(module(controls, "_map_controls"))
            launch = scope.enter_context(module(launchers[name], "_map_launch"))
        except (Exception, SystemExit):
            return "import"
        # The trampoline performs every method and callback lookup after start.
        run = launch.run
        gc.collect(0)
        start = tick() if tick is not None else None
        try:
            answer = run(app, methods, package, batch)
        except (Exception, SystemExit):
            return "raised"
        elapsed = tick() - start if tick is not None else 1
    need(type(elapsed) is int and 0 < elapsed < 2**63, "clock resolution or reversal")
    if batch != original:
        return "changed"
    if (type(answer) is not tuple or len(answer) != len(expected) or
            any(type(v) is not type(expected[0]) for v in answer) or answer != expected):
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
    return dict(input=job["input"], answer=job["answer"], order=order, ns=ns)


def run(pin, package, aux, build, codes, tick=None):
    entries = {}
    for index, code in enumerate(codes):
        registration = pin["entries"][code]
        if registration["status"] != "ok":
            entries[code] = dict(status="skipped")
            continue
        current, app_code, cases = prepare(code, pin["suite"])
        if p.wire(registration) != p.wire(current):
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
