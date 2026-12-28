"""Generate first-call batches, verify applications, measure complete outputs and replay."""
from contextlib import contextmanager, ExitStack
from functools import partial
import gc
import marshal
from random import Random
import re
import sys
from types import ModuleType

import protocol as p
from protocol import need

TYPES = (int, str, bytes)
TEXT_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff]")
PRINTABLE = re.compile(rb"[ -~]{1,96}")


def stamp(values):
    return p.digest(ascii(values).encode("ascii"))


def source(path, expected):
    raw = path.read_bytes()
    need(p.digest(raw) == expected, "source changed during run")
    # Compile locally. Bytecode is never loaded from disk or another interpreter.
    try:
        return marshal.dumps(compile(raw, str(path), "exec", dont_inherit=True))
    except (SyntaxError, ValueError, TypeError):
        return None


@contextmanager
def module(compiled, name):
    key = "_first_maps_" + name
    need(key not in sys.modules, "duplicate namespace")
    mod = ModuleType(key)
    sys.modules[key] = mod
    try:
        exec(marshal.loads(compiled), mod.__dict__)
        yield mod
    finally:
        del sys.modules[key]


def generated(app, kind, seed, n):
    items = app.unique(seed, n)
    cls = TYPES[p.KINDS.index(kind)]
    need(type(items) is tuple and len(items) == n and
         all(type(x) is cls for x in items) and len(set(items)) == n, "invalid unique pool")
    if kind == "int":
        need(all(0 <= x <= 10**12 for x in items), "integer input")
    elif kind == "bytes":
        need(all(map(PRINTABLE.fullmatch, items)), "bytes input")
    else:
        need(all(1 <= len(x) <= 96 and not TEXT_CONTROL.search(x) for x in items), "text input")
    return items


def converted(app, items, kind=None):
    values = tuple(app.convert(x) for x in items)
    cls = type(values[0])
    need(cls in TYPES and all(type(x) is cls for x in values) and
         (kind is None or cls.__name__ == kind), "output type")
    if cls is int:
        need(all(abs(x) < 2**62 for x in values), "integer output")
    else:
        need(all(len(x) <= 128 for x in values), "string output")
    return values


def equal(actual, expected):
    return (type(actual) is tuple and len(actual) == len(expected) and
            (not expected or all(type(x) is type(expected[0]) for x in actual)) and
            actual == expected)


def visible(app, kind):
    need(generated(app, kind, 1, 0) == () and equal(app.fast(()), ()), "empty")
    a, b = (generated(app, kind, i, 37) for i in (1, 2))
    need(a == generated(app, kind, 1, 37), "unstable seed")
    mixed = b[:3] + a[::-1] + a[2:5] * 10 + b
    values = converted(app, mixed)
    need(equal(app.fast(mixed), values) and equal(app.fast(a[:1]), converted(app, a[:1])),
         "mixed or singleton")
    return type(values[0]).__name__


def layouts(code, seed, n):
    """Return a fixed mix of index sequences. No control sees a seed or shape."""
    key = p.digest(f"first-maps-1/pool/{code}/{seed}/{n}".encode())
    rng = Random(int(key, 16))
    pool = list(range(8192))
    rng.shuffle(pool)
    repeated = pool[:n//16] * 16
    rng.shuffle(repeated)
    count = max(1, n//32)
    head = pool[:count] * (n//2//count)
    rng.shuffle(head)
    tail = pool[count:count+n//2]
    return tuple(map(tuple, (repeated, pool[:n], head + tail, tail + head)))


def prepare(lock, entries, code):
    """Build an application's oracle without calling any timed method on the test batches."""
    skipped = p.excluded(lock, code)
    if skipped:
        return {"status": skipped}, None, None
    path = entries / code / "application.py"
    compiled = source(path, lock["applications"][code])
    kind = p.KIND[code]
    stage, seed = "import", None
    try:
        with module(compiled, "generator") as app:
            stage = "descriptor"
            label = app.label()
            need(p.description(label) and app.label() == label and
                 all(callable(getattr(app, k)) for k in ("unique", "convert", "fast")), "descriptor")
            stage = "visible"
            output = visible(app, kind)
            jobs, payloads, pools, seen = [], [], [], set()
            for seed in p.SEEDS:
                stage = "generate"
                items = generated(app, kind, seed, 8192)
                stage = "convert"
                values = converted(app, items, output)
                pools.append([stamp(items), stamp(values)])
                stage = "duplicate"
                for n in p.SIZES:
                    for layout in layouts(code, seed, n):
                        batch = tuple(map(items.__getitem__, layout))
                        expected = tuple(map(values.__getitem__, layout))
                        job = p.JOBS[len(jobs)]
                        key = stamp(batch)
                        need(key not in seen and len(batch) == n and len(set(batch)) == job["unique"],
                             "duplicate batch or changed support")
                        seen.add(key)
                        jobs.append(dict(job, input=key, answer=stamp(expected)))
                        payloads.append((batch, expected))
            need(len({pair[0] for pair in pools}) > 1, "unchanged seed pools")
            row = dict(status="ok", label=label, output=output, pools=pools, jobs=jobs)
            return row, compiled, payloads
    except (Exception, SystemExit):
        return dict(status="failed", step=stage, seed=seed), None, None


def admit(lock, entries):
    records = {}
    for code in p.CODES:
        records[code] = prepare(lock, entries, code)[0]
        if records[code]["status"] != "ok":
            print(code, records[code])
    data = dict(format=p.FORMAT, source=p.mark(lock), entries=records)
    p.validate_admission(data, lock)
    return data


def fresh(items):
    """Reconstruct item values as well as container to avoid reusing cached string hashes."""
    if type(items[0]) is bytes:
        return tuple(map(bytes, map(bytearray, items)))
    if type(items[0]) is str:
        return tuple(map(bytes.decode, map(str.encode, items)))
    return tuple(n + 0 for n in items)


def helpers(lock):
    first = source(p.HERE / "frozen/first.py", p.MODULE)
    methods = source(p.HERE / "methods.py", lock["files"]["methods.py"])
    return first, methods


def invoke(name, compiled, auxiliary, payload, job, tick):
    items, expected = payload
    with ExitStack() as scope:
        try:
            app = scope.enter_context(module(compiled, "application"))
            if name == "Author":
                run = app.fast
            elif name == "Map":
                first = scope.enter_context(module(auxiliary[0], "first"))
                run = partial(first.map_once, app.convert)
            else:
                controls = scope.enter_context(module(auxiliary[1], "controls"))
                run = partial(getattr(controls, name.lower()), app.convert)
        except (Exception, SystemExit):
            return "import"
        batch = fresh(items)
        gc.collect(0)
        if tick is None:
            try:
                result = run(batch)
            except (Exception, SystemExit):
                return "raised"
            elapsed = 1
        else:
            start = tick()
            try:
                result = run(batch)
            except (Exception, SystemExit):
                return "raised"
            elapsed = tick() - start
            need(0 < elapsed < 2**63, "clock resolution or reversal")
        if batch != items:
            return "changed"
        if not equal(result, expected) or stamp(result) != job["answer"]:
            return "wrong"
        return elapsed


def collect(lock, entries, data, runtime, tick=None, progress=True):
    tag = p.version(runtime)
    results = {}
    auxiliary = helpers(lock)
    for index, code in enumerate(p.CODES):
        current, compiled, payloads = prepare(lock, entries, code)
        if p.wire(current) != p.wire(data["entries"][code]):
            results[code] = {"status": "drift"}
            if progress:
                print("Registration drift", code)
        elif current["status"] != "ok":
            results[code] = {"status": "skipped"}
        else:
            rows = []
            for i, (payload, job) in enumerate(zip(payloads, current["jobs"], strict=True)):
                order = p.order(code, job, tag)
                ns = [invoke(name, compiled, auxiliary, payload, job, tick) for name in order]
                rows.append(dict(input=job["input"], answer=job["answer"], order=order, ns=ns))
                if progress:
                    for name, value in zip(order, ns):
                        if type(value) is str:
                            print("Failure", code, i, name, value)
            results[code] = dict(status="checked", rows=rows)
        if progress and (index + 1) % 11 == 0:
            print("Checked through", code, file=sys.stderr, flush=True)
    record = dict(format=p.FORMAT, admission=p.mark(data), runtime=runtime, entries=results)
    p.validate(record, data)
    return record


def replay(record, lock, entries, data):
    p.validate(record, data)
    observed = collect(lock, entries, data, record["runtime"])
    for code in p.CODES:
        prior = record["entries"][code]
        if "rows" in prior:
            prior = dict(prior, rows=[dict(row, ns=[1 if type(t) is int else t for t in row["ns"]])
                                      for row in prior["rows"]])
        need(p.wire(observed["entries"][code]) == p.wire(prior), "outcome changed for " + code)
