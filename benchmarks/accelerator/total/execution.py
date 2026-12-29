"""Build the fixed jobs. Executing a submission requires prior human inspection."""
from contextlib import contextmanager, ExitStack
import gc
from itertools import groupby
import marshal
import re
import sys
from types import ModuleType

import protocol as p
from protocol import need


def source(path, expected):
    raw = path.read_bytes()
    need(p.digest(raw) == expected, "source changed")
    try:
        # Marshal only bytecode compiled here from the checked source, never a file.
        return marshal.dumps(compile(raw, path.name, "exec", dont_inherit=True))
    except (ValueError, TypeError, SyntaxError):
        return None


@contextmanager
def module(image, label):
    key = "_total_" + label
    need(key not in sys.modules, "namespace collision")
    mod = sys.modules[key] = ModuleType(key)
    try:
        exec(marshal.loads(image), mod.__dict__)
        yield mod
    finally:
        del sys.modules[key]


def validate(values, n, kind):
    need(type(values) is tuple and len(values) == n and kind in p.KINDS, "value shape")
    exact = (int, str, bytes)[p.KINDS.index(kind)]
    need(all(type(x) is exact for x in values), "value type")
    if exact is int:
        need(all(0 <= x <= 10**15 for x in values), "integer range")
    else:
        bound = re.compile(r"[ -~]{1,120}" if exact is str else rb"[ -~]{1,120}")
        need(all(map(bound.fullmatch, values)), "text range")


def shuffle(spec):
    positions = list(range(spec["raw"])) * (spec["n"] // spec["raw"])
    state = int(p.mark([p.FORMAT, "shuffle", spec])[:8], 16)
    for i in range(len(positions)-1, 0, -1):
        state = (1664525 * state + 1013904223) & 0xffffffff
        j = state * (i+1) >> 32
        positions[i], positions[j] = positions[j], positions[i]
    return positions


def stamp(values):
    return p.digest(ascii(values).encode("ascii"))


def batches(lock, stage):
    for code, jobs in groupby(p.requests(stage), key=lambda job: job["app"]):
        path = p.POOL / "entries" / code / "application.py"
        image = source(path, lock["applications"][code])
        output = None
        for seed, group in groupby(jobs, key=lambda job: job["seed"]):
            prefix = ()
            for spec in group:
                r, k = spec["raw"], spec["keys"]
                with module(image, "oracle") as app:
                    raw = app.make(seed, r, k)
                    validate(raw, r, p.RAW[code])
                    need(len(set(raw)) == r, "duplicate raw values in pool")
                    keys = tuple(map(app.prepare, raw))
                    validate(keys, r, p.PREPARED[code])
                    m = min(k, len(prefix))
                    need(len(set(keys)) == k and keys == keys[:k] * (r//k) and
                         keys[:m] == prefix[:m], "prepared value cycle changed")
                    if k > len(prefix):
                        prefix = keys[:k]
                    answers = tuple(map(app.finish, keys))
                    output = output or type(answers[0]).__name__
                    validate(answers, r, output)
                order = shuffle(spec)
                items, middle, expected = (tuple(map(pool.__getitem__, order))
                                           for pool in (raw, keys, answers))
                yield dict(spec, input=stamp(items), prepared=stamp(middle),
                           answer=stamp(expected)), image, items, expected


def register(lock, checks, choice):
    meta = p.header(lock, checks, choice)
    panel = dict(meta, jobs=[row for row, *_ in batches(lock, meta["stage"])])
    p.panel_check(panel, lock, checks, choice)
    return panel


def fresh(items):
    if not items:
        return ()
    if type(items[0]) is str:
        plain = map(bytes.decode, map(str.encode, items))
        return tuple("".join((s, "")) if len(s) == 1 else s for s in plain)
    if type(items[0]) is bytes:
        plain = map(bytes, map(bytearray, items))
        return tuple(b"".join((s, b"")) if len(s) == 1 else s for s in plain)
    return tuple(x+0 for x in items)


def separate(original, copies):
    need(len({id(original), *map(id, copies)}) == len(copies)+1, "tuple reuse")
    if type(original[0]) in (str, bytes):
        prior = set(map(id, original))
        for batch in copies:
            before = len(prior)
            prior.update(map(id, batch))
            need(len(prior) == before+len(batch), "raw text or bytes reuse")


def same(actual, expected):
    return (type(actual) is tuple and len(actual) == len(expected) and
            all(type(x) is type(expected[0]) for x in actual) and actual == expected)


def methods(lock, entries, codes):
    simple = source(p.HERE / "methods.py", lock["files"]["methods.py"])
    portable = source(p.HERE / "frozen/first.py", lock["files"]["frozen/first.py"])
    images = {name: (simple, name.lower()) for name in ("Direct", "Keys", "Cache")}
    images["Map"] = portable, "map_stages"
    for code in codes:
        path = entries / code / "candidate.py"
        images[code] = source(path, lock["submissions"][code]["candidate.py"]), "run"
    return images


def invoke(app_image, method, items, expected, copies, tick):
    image, attr = method
    with ExitStack() as contexts:
        try:
            app = contexts.enter_context(module(app_image, "application"))
            impl = contexts.enter_context(module(image, "method"))
            run, prepare, finish = getattr(impl, attr), app.prepare, app.finish
        except (Exception, SystemExit):
            return "import"
        batch = fresh(items)
        copies.append(batch)
        gc.collect(0)
        need(gc.isenabled(), "GC disabled")
        start = tick() if tick else 0
        try:
            answer = run(prepare, finish, batch)
        except (Exception, SystemExit):
            elapsed = tick()-start if tick else 1
            need(p.success(elapsed), "clock did not advance")
            return [elapsed, "raised"]
        elapsed = tick()-start if tick else 1
        need(p.success(elapsed), "clock did not advance")
        if not same(batch, items):
            return [elapsed, "changed"]
        if not same(answer, expected):
            return [elapsed, "wrong"]
        return elapsed


def collect(lock, entries, checks, choice, panel, runtime, tick=None, progress=True):
    tag = p.version(runtime)
    p.panel_check(panel, lock, checks, choice)
    need(runtime == checks[p.BUILDS.index(tag)]["runtime"], "different interpreter")
    codes = p.eligible(lock, checks) if choice is None else choice["picks"]
    images = methods(lock, entries, codes)
    rows = []
    for saved, generated in zip(panel["jobs"], batches(lock, panel["stage"]), strict=True):
        job, image, items, answer = generated
        need(saved == job, "workload changed")
        order = p.order(job, codes, tag)
        copies = []
        observations = [invoke(image, images[name], items, answer, copies, tick) for name in order]
        separate(items, copies)
        rows.append(dict(job=p.mark(job), order=order, ns=observations))
        if progress and len(rows) % 108 == 0:
            print(panel["stage"], len(rows), "of", len(panel["jobs"]), flush=True)
    result = dict(p.header(lock, checks, choice), panel=p.mark(panel), runtime=runtime, rows=rows)
    p.validate(result, lock, checks, choice, panel)
    return result


def outcomes(data):
    """Keep the entire non-clock transcript, including recorded failures."""
    def normalized(v):
        return 1 if p.success(v) else [1, v[1]] if type(v) is list else v
    return dict(data, rows=[dict(r, ns=list(map(normalized, r["ns"]))) for r in data["rows"]])
