"""Independent differential tests for two trusted interval modules."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, payload):
        object.__setattr__(self, "payload", payload)

    def reject(self, *args):
        raise AssertionError("unexpected operation on an opaque value")

    __setattr__ = __delattr__ = __eq__ = __ne__ = __bool__ = reject
    __lt__ = __gt__ = __ge__ = __le__ = __repr__ = __iter__ = reject


# Seven labels per roll. Advancing to a new roll adds eleven time units.
def schedule(piece, offset, used):
    assert type(piece) is tuple and piece
    elapsed = completion = 0
    for pos, job in enumerate(piece, offset):
        rolls, used = divmod(used + job.payload, 7)
        elapsed += 1 + pos % 5 + job.payload + rolls * 11
        completion += elapsed
    return used, Opaque((len(piece), elapsed, completion))


def append_schedule(left, right):
    n, t, c = left.payload
    m, u, d = right.payload
    return Opaque((n + m, t + u, c + d + m*t))


def manifest(piece, offset, state):
    assert type(piece) is tuple and piece
    return state, Opaque(tuple((pos, job.payload) for pos, job in enumerate(piece, offset)))


def append_manifest(left, right):
    return Opaque(left.payload + right.payload)


def expected(model, action, args, stateful):
    if action == "query":
        lo, hi, start = args
        if not stateful:
            return 0, tuple(enumerate(model[lo:hi], lo))
        # Cumulative consumption determines the number of roll changes.
        units = start
        fixed = elapsed = completion = 0
        for pos in range(lo, hi):
            units += model[pos]
            fixed += 1 + pos % 5 + model[pos]
            elapsed = fixed + 11 * (units // 7)
            completion += elapsed
        return units % 7, (hi - lo, elapsed, completion)

    pos, n, start = args
    value = model[pos]
    if not stateful:
        return 0, ((pos, value),) * n
    # Sum floor((start + j*value)/7) for j=1..n in groups of seven.
    groups, rest = divmod(n, 7)
    first = [(start + j*value) // 7 for j in range(1, 8)]
    rolls = groups * sum(first) + 7 * value * groups * (groups - 1) // 2
    rolls += sum(first[:rest]) + rest * groups * value
    consumed = start + n*value
    fixed = 1 + pos % 5 + value
    return consumed % 7, (n, n*fixed + 11*(consumed // 7),
                          fixed*n*(n+1)//2 + 11*rolls)


def ordinary():
    rng = Random(1)
    for turn in range(14):
        state = turn % 7
        p = rng.randrange(137)
        yield "query", (0, 137, state)
        yield "query", (3, 134, state)
        yield "query", (9, 137, (state + 4) % 7)
        yield "repeat", (p, 17 + turn, state)
        yield "repeat", (p, 2**63 - 1, state)
        yield "replace", (((p, 3), ((p + 16) % 137, 8), (p, 11)),)
        yield "repeat", (p, 2**63 - 1, state)
        yield "query", (0, 137, state)
        yield "query", (p, p, state)
        yield "repeat", (p, 0, state)
        if turn in (4, 10):
            yield "clear", ()
            yield "query", (0, 137, state)
    yield "replace", ((),)


def adverse():
    # Width 13 gives stride 3. Fill both arms of eight divider levels.
    yield "query", (0, 7, 0)
    for level in range(2, 10):
        span = 3 << level
        for lo in range(0, 1536, span):
            yield "query", (lo, lo + span, 0)
    # Add ten nonaligned endpoints, crossing the directional entry budget.
    for lo in range(0, 60, 12):
        yield "query", (lo + 1, lo + 11, 0)
    # Distinct short requests also force turnover of the exact reply cache.
    for lo in range(260):
        yield "query", (lo, lo + 1, 0)

    changes = ((), ((766, 9), (767, 5), (768, 1), (767, 12), (1536, 4)),
               tuple((i, 13) for i in range(0, 1537, 26)))
    for edits in changes:
        yield "replace", (edits,)
        for lo, hi in ((0, 1537), (0, 769), (1, 1536), (0, 1536),
                       (767, 1536), (765, 1536), (765, 1537),
                       (4, 769), (4, 770), (4, 771), (765, 772),
                       (1, 1537), (1537, 1537)):
            yield "query", (lo, hi, 0)
        for i in (766, 767, 768, 1536):
            yield "repeat", (i, 23, 0)
    yield "clear", ()
    yield "query", (0, 1537, 0)
    yield "repeat", (767, 23, 0)


def same(actual, want):
    if type(actual) is not type(want):
        return False
    if type(want) is tuple:
        return len(actual) == len(want) and all(same(a, b) for a, b in zip(actual, want))
    return actual == want


def check(pair, want, where):
    if type(pair) is not tuple or len(pair) != 2 or type(pair[1]) is not Opaque:
        raise AssertionError((where, "wrong reply shape"))
    if not same((pair[0], pair[1].payload), want):
        raise AssertionError((where, "ordered result or value type differs"))


def run(base, candidate, stateful):
    name = "schedule" if stateful else "manifest"
    rng = Random(2)
    model = [rng.randrange(1, 13) for _ in range(137 if stateful else 1537)]
    items = tuple(map(Opaque, model))
    if stateful:
        callbacks = schedule, append_schedule, Opaque((0, 0, 0))
        states, steps = 7, ordinary()
    else:
        callbacks = manifest, append_manifest, Opaque(())
        states, steps = 1, adverse()
    engines = (base(items, *callbacks, width=13, states=states),
               candidate.make(base, items, *callbacks, width=13, states=states))
    counts = dict.fromkeys(("query", "repeat", "replace", "clear"), 0)
    saved = []
    for step, (action, args) in enumerate(steps, 1):
        counts[action] += 1
        want = None
        if action == "replace":
            for pos, value in args[0]:
                model[pos] = value
            args = (tuple((i, Opaque(v)) for i, v in args[0]),)
        elif action != "clear":
            want = expected(model, action, args, stateful)
        for implementation, engine in zip(("base", "candidate"), engines):
            where = name, implementation, step, action
            try:
                result = getattr(engine, action)(*args)
            except Exception as exc:
                raise AssertionError((where, "exception during valid call")) from exc
            if want is None:
                if result is not None:
                    raise AssertionError((where, "mutator returned a value"))
            else:
                check(result, want, where)
                saved.append((result, want, where))
    del engine, engines
    for pair, want, where in saved:
        check(pair, want, ("retained", where))
    print(name, counts, "per evaluator,", len(saved), "retained replies")


def main(original, submitted):
    base = load("tested_interval", original).Interval
    candidate = load("tested_candidate", submitted)
    run(base, candidate, True)
    run(base, candidate, False)
    print("PASS")


if __name__ == "__main__":
    main(*argv[1:])
