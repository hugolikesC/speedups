"""Construct dual inputs, execute first calls and replay trusted programs."""
from contextlib import contextmanager, ExitStack
from functools import partial
import gc
from itertools import groupby
import marshal
import re
import sys
from types import ModuleType

import protocol as p
from protocol import need

TYPES = (int, str, bytes)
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


def validate(values, n, kind):
    need(type(values) is tuple and len(values) == n and
         all(type(x) is TYPES[p.KINDS.index(kind)] for x in values), "type or size")
    if kind == "int":
        need(all(0 <= x <= 10**15 for x in values), "integer range")
    else:
        pattern = re.compile(r"[ -~]{1,120}" if kind == "str" else rb"[ -~]{1,120}")
        need(all(map(pattern.fullmatch, values)), "ASCII bounds")


def equal(actual, expected):
    return (type(actual) is tuple and len(actual) == len(expected) and
            (not expected or all(type(x) is type(expected[0]) for x in actual)) and
            actual == expected)


def permutation(job):
    state = int(p.mark((p.FORMAT, "shuffle", job))[:8], 16)
    order = list(range(job["size"]))
    for i in range(len(order)-1, 0, -1):
        state = (1664525 * state + 1013904223) & 0xffffffff
        j = state * (i+1) >> 32
        order[i], order[j] = order[j], order[i]
    return order


def fresh(items):
    if type(items[0]) is bytes:
        copied = map(bytes, map(bytearray, items))
        return tuple(b"".join((key, b"")) if len(key) == 1 else key for key in copied)
    if type(items[0]) is str:
        copied = map(bytes.decode, map(str.encode, items))
        return tuple("".join((key, "")) if len(key) == 1 else key for key in copied)
    return tuple(n + 0 for n in items)


def batches(lock, stage):
    """Register aligned inputs and intermediate and final value fingerprints."""
    for code, jobs in groupby(p.requests(stage), key=lambda r: r["app"]):
        path = p.POOL / "entries" / code / "application.py"
        compiled = source(path, lock["applications"][code])
        output = None
        for seed, group in groupby(jobs, key=lambda r: r["seed"]):
            prefix = ()
            for job in group:
                n, k = job["size"], job["unique"]
                with module(compiled, "generator") as app:
                    original = app.make(seed, n, k)
                    validate(original, n, p.KIND[code])
                    need(len(set(original)) == n, "distinct raw inputs")
                    keys = tuple(map(app.prepare, original))
                    validate(keys, n, p.PREPARED[code])
                    m = min(k, len(prefix))
                    need(len(set(keys)) == k and keys == keys[:k] * (n//k) and
                         keys[:m] == prefix[:m], "residue property")
                    if k > len(prefix):
                        prefix = keys[:k]
                    values = tuple(map(app.finish, keys))
                    if output is None:
                        output = type(values[0]).__name__
                    validate(values, n, output)
                indices = permutation(job)
                items, middle, answer = (tuple(map(a.__getitem__, indices))
                                         for a in (original, keys, values))
                row = dict(job, input=stamp(items), prepared=stamp(middle), answer=stamp(answer))
                yield row, compiled, items, answer


def register(lock, probes, choice):
    jobs = [row for row, *_ in batches(lock, p.stage(choice))]
    panel = dict(p.header(lock, probes, choice), jobs=jobs)
    p.validate_panel(panel, lock, probes, choice)
    return panel


def helpers(lock, entries, codes):
    compiled = {name: source(p.HERE / name, lock["controls"][name]) for name in p.SHARED}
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
                    src, attr = "frozen/first.py", "map_stages"
                else:
                    src, attr = name, "run"
                impl = contexts.enter_context(module(sources[src], "method"))
                run = partial(getattr(impl, attr), app.prepare, app.finish)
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
