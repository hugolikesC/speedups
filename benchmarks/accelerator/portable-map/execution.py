"""Construct portable-map inputs, execute first calls and replay trusted programs."""
from contextlib import contextmanager, ExitStack
from functools import partial
import gc
from itertools import groupby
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
    key = "_portable_" + name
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


def layouts(code, seed, n):
    """Return a fixed mix of index sequences. No control sees a seed or shape."""
    key = p.digest(f"portable-map-1/pool/{code}/{seed}/{n}".encode())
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


def fresh(items):
    """Reconstruct item values as well as container to avoid reusing cached string hashes."""
    if type(items[0]) is bytes:
        return tuple(map(bytes, map(bytearray, items)))
    if type(items[0]) is str:
        return tuple(map(bytes.decode, map(str.encode, items)))
    return tuple(n + 0 for n in items)


def batches(lock, stage):
    """One independent conversion per pool item, no calls to a competing method."""
    for code, jobs in groupby(p.requests(stage), key=lambda r: r["app"]):
        path = p.POOL / "entries" / code / "application.py"
        compiled = source(path, lock["applications"][code])
        output, pools = None, set()
        for seed, group in groupby(jobs, key=lambda r: r["seed"]):
            with module(compiled, "generator") as app:
                keys = generated(app, p.KIND[code], seed, 8192)
                values = converted(app, keys, output)
                output = type(values[0]).__name__
            key = stamp(keys)
            need(key not in pools, "unchanged input pool")
            pools.add(key)
            indices = (ix for n in p.SIZES for ix in layouts(code, seed, n))
            for job, layout in zip(group, indices, strict=True):
                items = tuple(map(keys.__getitem__, layout))
                answer = tuple(map(values.__getitem__, layout))
                need(job["size"] == len(items) and job["unique"] == len(set(items)),
                     "layout drift")
                row = dict(job, input=stamp(items), answer=stamp(answer))
                yield row, compiled, items, answer


def register(lock, probes, choice):
    jobs = [row for row, *_ in batches(lock, p.stage(choice))]
    panel = dict(p.header(lock, probes, choice), jobs=jobs)
    p.validate_panel(panel, lock, probes, choice)
    return panel


def helpers(lock, entries, codes):
    compiled = {name: source(p.POOL / name, lock["controls"][name]) for name in p.SHARED}
    for c in codes:
        compiled[c] = source(entries / c / "candidate.py", lock["candidates"][c])
    return compiled


def invoke(name, app_code, sources, items, answer, row, tick):
    with ExitStack() as contexts:
        try:
            app = contexts.enter_context(module(app_code, "application"))
            if name == "Author":
                run = app.fast
            else:
                if name in ("Direct", "Keys"):
                    src, attr = "methods.py", name.lower()
                elif name == "Map":
                    src, attr = "frozen/first.py", "map_once"
                else:
                    src, attr = name, "run"
                impl = contexts.enter_context(module(sources[src], "method"))
                run = partial(getattr(impl, attr), app.convert)
        except (Exception, SystemExit):
            return "import"
        batch = fresh(items)
        gc.collect(0)
        need(gc.isenabled(), "GC disabled")
        start = tick() if tick else 0
        try:
            actual = run(batch)
        except (Exception, SystemExit):
            elapsed = tick() - start if tick else 1
            return [elapsed, "raised"]
        elapsed = tick() - start if tick else 1
        if not equal(batch, items):
            return [elapsed, "changed"]
        if not equal(actual, answer) or stamp(actual) != row["answer"]:
            return [elapsed, "wrong"]
        return elapsed


def collect(lock, entries, probes, choice, panel, runtime, tick=None, progress=True):
    p.validate_panel(panel, lock, probes, choice)
    tag = p.version(runtime)
    need(probes[p.BUILDS.index(tag)]["runtime"] == runtime, "different probe interpreter")
    codes = p.qualified(probes, lock) if choice is None else choice["picks"]
    sources = helpers(lock, entries, codes)
    rows = []
    for i, (payload, job) in enumerate(zip(batches(lock, p.stage(choice)), panel["jobs"], strict=True)):
        row, compiled, items, answer = payload
        need(row == job, "job drift before call " + str(i))
        names = p.order(row, codes, tag)
        times = []
        for name in names:
            value = invoke(name, compiled, sources, items, answer, row, tick)
            if progress and not p.success(value):
                print("Failure", i, row["app"], name, value, file=sys.stderr)
            times.append(value)
        rows.append(dict(input=row["input"], answer=row["answer"], order=names, ns=times))
        if progress and (i + 1) % 108 == 0:
            print("Checked", i + 1, "of", len(panel["jobs"]), file=sys.stderr, flush=True)
    data = dict(p.header(lock, probes, choice), panel=p.mark(panel), runtime=runtime, results=rows)
    p.validate(data, lock, probes, choice, panel)
    return data


def replay(record, lock, entries, probes, choice, panel, progress=True):
    """Compare all results, including failures, ignoring only physical durations."""
    p.validate(record, lock, probes, choice, panel)
    new = collect(lock, entries, probes, choice, panel, record["runtime"], progress=progress)
    for i, (before, after) in enumerate(zip(record["results"], new["results"], strict=True)):
        expected = [1 if p.success(n) else n if n == "import" else [1, n[1]] for n in before["ns"]]
        need(dict(before, ns=expected) == after, "changed job outcome " + str(i))
