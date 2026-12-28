"""Prepare trusted inputs, run exactly one invocation and replay recorded outcomes."""
from contextlib import contextmanager, ExitStack
from functools import partial
import gc
import marshal
from types import ModuleType
import sys

import protocol as p
from protocol import need

sys.path.insert(0, str(p.HERE.parent))
try:
    import oracle as o
finally:
    # Keep this study's tables module ahead of the earlier one.
    sys.path.pop(0)


def compile_source(path, expected):
    source = path.read_bytes()
    need(p.digest(source) == expected, "changed source file")
    try:
        return marshal.dumps(compile(source, str(path), "exec", dont_inherit=True))
    except (SyntaxError, ValueError, TypeError):
        return None


@contextmanager
def fresh_module(code, name):
    """Only deserialize bytecode freshly compiled here. Never accept external bytecode."""
    name = "_first_job_" + name
    need(name not in sys.modules, "namespace collision")
    module = ModuleType(name)
    sys.modules[name] = module
    try:
        # A new code object also resets its adaptive interpreter state.
        exec(marshal.loads(code), module.__dict__)
        yield module
    finally:
        del sys.modules[name]


def generate(lock, choice):
    labels = p.descriptors()
    seen = {}
    for i, request in enumerate(p.requests(choice)):
        code = request["app"]
        family = p.FAMILY[code]
        module = compile_source(p.HERE.parent / code / "workload.py", lock["apps"][code])
        with fresh_module(module, "generator") as app:
            label, k = o.descriptor(app, family)
            need((label, k) == labels[code], "application metadata changed")
            payload = o.generate(app, family, request["seed"], k)[request["traffic"]]
            expected, _ = o.answer(app, family, payload, k)
            if request["scope"] == "first":
                payload = payload[0], payload[1][:1]
                expected = expected[:1]
            key = o.stamp(payload)
            earlier = seen.setdefault((code, key), i)
            job = dict(request, label=label, k=k, frames=len(payload[1]),
                       positions=sum(len(items) for _, items in payload[1]), input=key,
                       answer=o.stamp(expected), repeat=None if earlier == i else earlier)
        yield job, payload, expected, module


def panel(lock, choice):
    result = dict(p.header(lock, choice), jobs=[job for job, *_ in generate(lock, choice)])
    p.validate_panel(result, lock, choice)
    return result


def probes():
    high = 1 << 121
    rows = ((-high, 0, -2, 3, 3, 0, 8, 6, high),
            (3, 3, 0, -2, -high), (3, 3, 0, -2, -high),
            (0, 3, 0, 3, 3, -2, high), (3, 3, 3, 3), (-8, high, 0, 0))
    initial = (("A", 2), ("B", -7), ("gate", 0), ("C", high))
    edits = ((), (("gate", 1),), (("A", 9),), (("A", 9), ("C", -high)),
             (("gate", 0), ("B", -high)), (("gate", 1),))
    for state in ((), initial):
        for frames, k in (((), 0), ((), 1), ((((), ()),), 0)):
            yield state, frames, k
        for k in (0, 1, 3, 4):
            frames = tuple(zip(edits if state else ((),)*len(rows), rows))
            yield state, frames, k
            yield state, (((), (high,)),), min(1, k)
        changed = (("A", -high),) if state else ()
        yield state, (((), (3,)), (changed, ()), ((), (3,))), 0


def sample(initial, frames, k):
    allowed = {item for _, items in frames for item in items}

    def plain(n):
        need(n in allowed, "invented item")
        return -(n % 3) if abs(n) < 100 else n

    def watched(n, read):
        need(n in allowed, "invented item")
        if n == 0:
            return 0
        if n > 5:
            return n - read("C")
        key = "A" if read("gate") == n % 2 else "B"
        return read(key) + read(key) - n

    def post(x):
        return -(x // 3)

    state = dict(initial)
    result = []
    for changes, items in frames:
        state.update(changes)
        values = tuple(post(watched(n, state.__getitem__) if initial else plain(n)) for n in items)
        if k:
            values = tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])
        result.append(values)
    return watched if initial else plain, post, (initial, frames), tuple(result)


def matches(payload, reference, result, expected):
    if payload != reference:
        return "mutation"
    try:
        o.compare(result, expected)
    except o.Invalid:
        return "wrong"
    return "ok"


def probe(code):
    where = "import"
    try:
        with fresh_module(code, "entry") as entry:
            where = "signature"
            run = entry.run
            for initial, frames, k in probes():
                score, post, payload, expected = sample(initial, frames, k)
                copied = o.fresh(payload)
                where = "exception"
                result = run(score, post, k, copied)
                status = matches(copied, payload, result, expected)
                if status != "ok":
                    return status
    except (Exception, SystemExit):
        return where
    return "ok"


def prepare(lock, choice, entries):
    codes = {}
    probes_seen = {}
    for name in p.slots(choice):
        reason = p.skipped(lock, name)
        if reason:
            probes_seen[name] = reason
        else:
            path = entries / name / "candidate.py"
            codes[name] = compile_source(path, lock["candidates"][name])
            probes_seen[name] = probe(codes[name])
    controls = compile_source(p.HERE.parent / "controls.py", lock["shared"]["controls.py"])
    return codes, probes_seen, controls


def invoke(name, job, payload, expected, app_code, controls, codes, tick):
    """Clock one fresh method on one job. Classification errors are outside the timer."""
    with ExitStack() as scope:
        where = "import"
        try:
            app = scope.enter_context(fresh_module(app_code, "application"))
            if name == "Special":
                run = app.special
            elif name in p.CONTROLS:
                module = scope.enter_context(fresh_module(controls, "control"))
                run = partial(getattr(module, name.lower()), app, p.FAMILY[job["app"]])
            else:
                module = scope.enter_context(fresh_module(codes[name], "entry"))
                where = "signature"
                run = partial(module.run, app.score, app.post, job["k"])
        except (Exception, SystemExit):
            return where
        copied = o.fresh(payload)
        gc.collect(0)
        if tick is None:
            try:
                result = run(copied)
            except (Exception, SystemExit):
                return "exception"
            elapsed = 1
        else:
            try:
                start = tick()
                result = run(copied)
            except (Exception, SystemExit):
                return "exception"
            elapsed = tick() - start
            need(elapsed > 0, "clock resolution or reversal")
        status = matches(copied, payload, result, expected)
        return elapsed if status == "ok" else status


def collect(lock, choice, panel, entries, runtime, tick=None, progress=False):
    build = p.version(runtime)
    codes, probes_seen, controls = prepare(lock, choice, entries)
    results = []
    for (job, payload, expected, app), registered in zip(generate(lock, choice),
                                                         panel["jobs"], strict=True):
        need(p.wire(job) == p.wire(registered), "input or answer changed")
        order = p.order(job, probes_seen, build)
        ns = [invoke(name, job, payload, expected, app, controls, codes, tick) for name in order]
        results.append(dict(job=job, order=order, ns=ns))
        if progress and len(results) % 24 == 0:
            print("Checked", len(results), "of", len(panel["jobs"]), file=sys.stderr, flush=True)
    record = dict(p.header(lock, choice), runtime=runtime, panel=p.mark(panel),
                  probes=probes_seen, results=results)
    p.validate(record, lock, choice, panel)
    return record


def replay(record, lock, choice, panel, entries, progress=False):
    p.validate(record, lock, choice, panel)
    check = collect(lock, choice, panel, entries, record["runtime"], progress=progress)
    normalized = [dict(row, ns=[1 if type(x) is int else x for x in row["ns"]])
                  for row in record["results"]]
    need(p.wire(check) == p.wire(dict(record, results=normalized)), "outcome changed on replay")
