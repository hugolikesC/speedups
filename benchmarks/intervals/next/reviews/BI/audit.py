"""Check two trusted interval implementations against a carousel stock ledger."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ("fields",)
    __hash__ = None

    def __init__(self, *fields):
        object.__setattr__(self, "fields", fields)

    def reject(self, *args):
        raise AssertionError("operation on opaque data")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = reject
    __setattr__ = __delattr__ = __bool__ = __repr__ = reject


EMPTY = Opaque()
MAX = (1 << 63) - 1


def scanner(heads):
    def scan(piece, offset, state):
        if (type(piece) is not tuple or not piece or type(offset) is not int
                or type(state) is not int or not 0 <= state < heads):
            raise AssertionError("bad scan arguments")
        net = 0
        for tick, item in enumerate(piece, 1):
            pos = offset + tick - 1
            advance, units, home = item.fields
            state = ((0 if home else state) + advance) % heads
            net += units * (state + 1) + pos % 5 - 2
            if tick == 1 or net < low[0]:
                low = net, tick, pos, state, home
        return state, Opaque(len(piece), net, *low)
    return scan


def join(left, right):
    a, b = left.fields, right.fields
    if not a:
        return right
    if not b:
        return left
    low = a[2:]
    if a[1] + b[2] < a[2]:
        low = (a[1] + b[2], a[0] + b[3], *b[4:])
    return Opaque(a[0] + b[0], a[1] + b[1], *low)


def periodic(item, pos, count, state=0, *, heads):
    # Every phase repeats after 'heads' visits, even with homing enabled.
    step, amount, home = item.fields
    cycle = [(step if home else state + t * step) % heads
             for t in range(1, heads + 1)]
    sums = list(accumulate((amount * (h + 1) + pos % 5 - 2 for h in cycle),
                           initial=0))
    rounds, tail = divmod(count, heads)
    net = rounds * sums[-1] + sums[tail]
    choices = []
    for t in range(1, heads + 1):
        # Within a phase the running balance is an arithmetic progression.
        k = (count - t) // heads if sums[-1] < 0 else 0
        choices.append((sums[t] + k * sums[-1], t + k * heads))
    low, tick = min(choices)
    return cycle[tail - 1], (count, net, low, tick, pos,
                             cycle[(tick - 1) % heads], home)


def oracle(data, method, x, y, state=0, *, heads):
    if method == "repeat" and y > 256:
        return periodic(data[x], x, y, state, heads=heads)
    positions = range(x, y) if method == "query" else (x,) * y
    if not positions:
        return state, ()
    events, changes = [], []
    for pos in positions:
        step, amount, home = data[pos].fields
        if home:
            state = 0
        state = (state + step) % heads
        events.append((pos, state, home))
        changes.append(amount + state * amount + (pos % 5 - 2))
    levels = list(accumulate(changes))
    low = min(levels)
    first = levels.index(low)
    return state, (len(levels), levels[-1], low, first + 1, *events[first])


def ordinary():
    rng = Random(1)
    for batch in range(12):
        lo = rng.randrange(43)
        hi = lo + rng.randrange(1, 29)
        slot = rng.randrange(lo, hi)
        state = rng.randrange(5)
        yield "query", lo, hi, state
        yield "query", lo, hi, state
        yield "query", lo, hi + 1
        yield "repeat", slot, 15
        yield "repeat", slot, 51, state
        edit = Opaque(rng.randrange(-3, 4), rng.randrange(-8, 9), batch % 4 == 0)
        yield "replace", ((slot, edit),)
        yield "repeat", slot, 51, state
        yield "query", lo, hi, state
        if batch % 4 == 3:
            yield "clear",
            yield "query", 0, 71, state


def adverse(items, heads):
    n = len(items)
    yield "query", n, n, heads - 1
    yield "repeat", 0, 0
    yield "replace", ()
    yield "query", 0, n
    if heads == 8:
        for i in range(264):
            yield "query", 6 + i // 16, 82 + i % 16, i % 8
        # One edit changes a different side at successive binary splits.
        for pos in (None, 79, 80):
            if pos is not None:
                yield "replace", ((pos, Opaque(3, -21, False)),)
            for s in (0, 2, 7):
                for lo, hi in ((64, 96), (64, 100), (15, 91), (0, n)):
                    yield "query", lo, hi, s
    if heads == 9:
        for i in range(40):
            yield "repeat", i, MAX
        yield "repeat", 0, MAX - 1
    for p in (64, 128):
        # Cache both sides in all states, then touch one side at a time.
        for pos in (p - 1, p):
            yield "repeat", pos, MAX, heads - 1
        for change in (None, p - 1, p):
            if change is not None:
                final = Opaque(-2, -11, change == p)
                yield "replace", ((change, final), (change, items[change]),
                                  (change, final), (change, final))
            yield "query", 0, n
            for s in range(heads):
                yield "query", p - 48, p + 17, s
                yield "query", p - 49, p + 18, s
                yield "query", p - 49, p + 17, s
            for pos in (p - 1, p):
                yield "repeat", pos, MAX, heads - 1
                yield "repeat", pos, (1 << 42) + 65, heads - 1
                yield "repeat", pos, 103, heads - 1
    yield "replace", ((n - 1, items[0]), (0, items[1]))
    yield "replace", ((17, items[4]),)
    yield "query", 0, n
    yield "query", n - 17, n
    yield "query", n - 18, n
    yield "replace", tuple(enumerate(reversed(items)))
    yield "query", 0, n
    yield "repeat", 64, MAX
    yield "clear",
    yield "query", 0, n
    yield "repeat", 64, MAX


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(b) is tuple:
        return len(a) == len(b) and all(same(i, j) for i, j in zip(a, b))
    return a == b


def verify(reply, expected):
    if expected is None:
        if reply is not None:
            raise AssertionError("mutator did not return None")
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Opaque:
        raise AssertionError("wrong reply shape")
    result = reply[0], reply[1].fields
    if not same(result, expected):
        raise AssertionError(f"received {result!r}, expected {expected!r}")
    if not expected[1] and reply[1] is not EMPTY:
        raise AssertionError("empty operation lost the supplied identity")


def check(base, make, label, items, width, heads, stream):
    args = items, scanner(heads), join, EMPTY
    engines = (("original", base(*args, width=width, states=heads)),
               ("candidate", make(base, *args, width=width, states=heads)))
    data = list(items)
    inputs = [(x, x.fields) for x in items]
    saved = []
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    for number, (op, *args) in enumerate(stream, 1):
        counts[op] += 1
        expected = None
        if op == "replace":
            for i, value in args[0]:
                inputs.append((value, value.fields))
                data[i] = value
        elif op != "clear":
            expected = oracle(data, op, *args, heads=heads)
            if op == "repeat" and heads <= args[1] <= 256:
                if not same(expected, periodic(data[args[0]], *args, heads=heads)):
                    raise AssertionError("period formula disagrees with replay")
        for engine, view in engines:
            where = f"{label} operation {number} {op} on {engine}"
            try:
                reply = getattr(view, op)(*args)
                verify(reply, expected)
            except Exception as exc:
                raise AssertionError(where) from exc
            if expected is not None:
                saved.append((where, reply, expected))
    for where, reply, expected in saved:
        try:
            verify(reply, expected)
        except Exception as exc:
            raise AssertionError(f"saved answer changed at {where}") from exc
    if any(not same(x.fields, old) for x, old in inputs):
        raise AssertionError(f"{label} changed input")
    print(label, sum(counts.values()), counts, "saved replies", len(saved))


def main(original, candidate):
    base = load("interval", original).Interval
    make = load("candidate", candidate).make
    items = tuple(Opaque(i % 4 - 1, i % 9 - 4, i % 23 == 5) for i in range(71))
    check(base, make, "ordinary", items, 11, 5, ordinary())
    items = tuple(Opaque(1, i % 9 - 4, False) for i in range(149))
    for heads in (1, 8, 9):
        check(base, make, f"adverse-{heads}", items, 17, heads, adverse(items, heads))
    print("PASS for these streams only. Large repeats use a periodic oracle.")


if __name__ == "__main__":
    main(*sys.argv[1:])
