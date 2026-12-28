"""Differential audit of editable motion records and repeated motor commands."""

from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv


MAXIMUM = (1 << 63) - 1


@dataclass(frozen=True, eq=False, repr=False)
class Opaque:
    value: object
    __hash__ = None

    def denied(self, *args):
        raise AssertionError("Opaque value inspected")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = denied
    __repr__ = __bool__ = __len__ = __iter__ = __getitem__ = denied


def join(left, right):
    if left is None:
        return right
    if right is None:
        return left
    n, x, integral = left.value
    m, y, later = right.value
    return Opaque((n + m, x + y, integral + later + m*x))


def scanner(trim, restart):
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        n = x = integral = 0
        for i, command in enumerate(piece, offset):
            if command.value != 0:
                x += command.value + (i % 3 - 1) + trim[state]
                integral += x
                n += 1
                state += 1
                if state == len(trim):
                    state = restart
        return state, Opaque((n, x, integral)) if n else None
    return scan


def expected(raw, trim, restart, method, a, b, state):
    # A move at ordinal j contributes to each of the next n-j positions.
    period = len(trim) - restart
    lead = max(0, restart - state)

    def phase(j):
        return state+j if j < lead else restart + (state+j-restart) % period

    if method == "query":
        motion = [raw[i] + i % 3 - 1 for i in range(a, b) if raw[i]]
        n = len(motion)
        steps = [v + trim[phase(j)] for j, v in enumerate(motion)]
        x = sum(steps)
        integral = sum((n-j)*v for j, v in enumerate(steps))
    else:
        n = b if raw[a] else 0
        x = integral = 0
        # Closed form for each phase's arithmetic progression of ordinals.
        for j in range(min(n, lead + period)):
            copies = 1 if j < lead else 1 + (n-1-j)//period
            step = raw[a] + a % 3 - 1 + trim[phase(j)]
            x += step * copies
            weights = copies*(n-j) - period*copies*(copies-1)//2
            integral += step * weights
    return phase(n), (n, x, integral) if n else None


def verify(reply, want, context):
    if want is None:
        if reply is not None:
            raise AssertionError((context, "mutator returned a value"))
        return
    if type(reply) is not tuple or len(reply) != 2:
        raise AssertionError((context, "expected a plain pair"))
    q, result = reply
    if type(q) is not int or q != want[0]:
        raise AssertionError((context, "expected state", want[0]))
    if want[1] is None:
        if result is not None:
            raise AssertionError((context, "expected identity"))
        return
    if type(result) is not Opaque:
        raise AssertionError((context, "expected opaque contribution"))
    value = result.value
    if type(value) is not tuple or any(type(x) is not int for x in value):
        raise AssertionError((context, "expected integer summary"))
    if value != want[1]:
        raise AssertionError((context, value, want[1]))


def ordinary():
    # Fourteen blocks. Warm the crossing summaries, including a clipped leaf.
    yield "query", 0, 53, 0
    for lo in range(18):
        for hi in range(53, 37, -1):
            yield "query", lo, hi, 0
    yield "query", 1, 53, 0
    yield "repeat", 52, 13, 0
    yield "replace", ((52, 0), (8, 4), (52, -9), (9, -2))
    yield "query", 52, 53, 0
    yield "repeat", 52, 13, 0
    yield "replace", tuple((i, i-30) for i in range(52, -1, -4)) + ((52, 0),)
    yield "query", 1, 53, 0
    yield "query", 0, 53, 0
    rng = Random(1)
    for j in range(24):
        if j % 8 == 0:
            yield "clear",
        i = rng.randrange(53)
        yield "replace", ((i, rng.randrange(-8, 9)), (i, rng.randrange(-8, 9)))
        yield "repeat", i, j, 0
        lo, hi = sorted((rng.randrange(54), rng.randrange(54)))
        yield "query", lo, hi, 0
        yield "query", 0, 53, 0


def adverse(states):
    # Extend the same walk in stages, then revisit shorter and longer counts.
    for q in range(states):
        yield "query", 1, 22, q
        yield "query", 4, 7, q
        for count in (0, 1, 2, 3, 6, 7, 8, 12, 13, MAXIMUM-1, MAXIMUM,
                      MAXIMUM, 4, 2**62, 17):
            yield "repeat", 5, count, q
    for i in range(23):
        for q in range(states):
            yield "repeat", i, MAXIMUM-i-q, q
    for value in (0, -17, 13):
        yield "replace", ((5, -3), (22, 7), (5, value))
        yield "replace", ()
        for q in range(states):
            yield "repeat", 5, MAXIMUM, q
            yield "query", 4, 7, q
            yield "query", 1, 22, q
            yield "query", 0, 23, q
            yield "query", 5, 5, q
        yield "clear",
        yield "repeat", 5, MAXIMUM, 0


def run(base, factory, name, raw, trim, restart, width, operations):
    args = tuple(map(Opaque, raw)), scanner(trim, restart), join, None
    standard = base(*args, width=width, states=len(trim))
    trial = factory(base, *args, width=width, states=len(trim))
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for number, op in enumerate(operations, 1):
        method = op[0]
        counts[method] += 1
        inputs, want = op[1:], None
        if method == "replace":
            inputs = (tuple((i, Opaque(x)) for i, x in op[1]),)
            for i, x in op[1]:
                raw[i] = x
        elif method != "clear":
            want = expected(raw, trim, restart, method, *inputs)
        for version, engine in (("base", standard), ("candidate", trial)):
            context = name, number, version, op
            reply = getattr(engine, method)(*inputs)
            verify(reply, want, context)
            if want is not None:
                saved.append((reply, want, context))
    print(name, counts, "total", sum(counts.values()))
    return saved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(base_path, candidate_path):
    base = load("original", base_path).Interval
    factory = load("reviewed", candidate_path).make
    raw = [i % 11 - 5 if i // 4 % 4 else 0 for i in range(53)]
    saved = run(base, factory, "ordinary", raw, (0,), 0, 4, ordinary())
    for trim in ((4, -3, 2, -1, 0, 1, -2), (4, -3, 1)):
        raw = [i - 11 for i in range(23)]
        saved.extend(run(base, factory, f"cycle-{len(trim)-2}", raw, trim, 2, 3,
                         adverse(len(trim))))
    for reply, want, context in saved:
        verify(reply, want, context)
    print("PASS. Saved replies checked after engine release", len(saved))


if __name__ == "__main__":
    main(*argv[1:])
