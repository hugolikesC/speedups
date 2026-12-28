"""Compare two reviewed interval modules against label stock accounting."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


class Box:
    __slots__ = ("fields",)
    __hash__ = None

    def __init__(self, fields):
        object.__setattr__(self, "fields", fields)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on opaque data")

    __eq__ = __ne__ = __bool__ = __repr__ = __setattr__ = __delattr__ = forbidden
    __lt__ = __le__ = __gt__ = __ge__ = forbidden


EMPTY = (0, 0, 0, None, None, None, None)


def callbacks(period):
    def scan(piece, offset, phase):
        assert type(piece) is tuple and piece
        assert type(offset) is type(phase) is int and 0 <= phase < period
        net = area = 0
        low = high = None
        for index, item in enumerate(piece, offset):
            loaded, printed = item.fields
            separators, phase = divmod(phase + printed, period)
            net += loaded - printed - separators
            area += net
            if low is None or net < low:
                low, first_low = net, index
            if high is None or net > high:
                high, first_high = net, index
        return phase, Box((len(piece), net, area, low, first_low, high, first_high))

    def join(left, right):
        n, d, a, low, il, high, ih = left.fields
        m, e, b, lo, jl, hi, jh = right.fields
        if not n:
            return right
        if not m:
            return left
        if d + lo < low:
            low, il = d + lo, jl
        if d + hi > high:
            high, ih = d + hi, jh
        return Box((n + m, d + e, a + b + m*d, low, il, high, ih))

    return scan, join, Box(EMPTY)


def literal(rows, positions, phase, period):
    balances = []
    supplied = printed = 0
    for pos in positions:
        load, jobs = rows[pos]
        supplied += load
        printed += jobs
        balances.append(supplied - printed - (phase + printed) // period)
    if not balances:
        return phase, EMPTY
    low, high = min(balances), max(balances)
    return (phase + printed) % period, (
        len(balances), balances[-1], sum(balances), low,
        positions[balances.index(low)], high, positions[balances.index(high)])


def repeated(rows, pos, count, phase, period):
    if count <= 100:
        return literal(rows, (pos,) * count, phase, period)
    # After period visits the phase has returned, whatever the print quantity.
    load, jobs = rows[pos]
    levels = [i * (load - jobs) - (phase + i*jobs) // period
              for i in range(1, period + 1)]
    laps, r = divmod(count, period)
    shift = levels[-1]
    tail = [v + laps * shift for v in levels[:r]]
    area = laps * sum(levels) + period * shift * (laps * (laps - 1) // 2) + sum(tail)
    extrema = levels + [v + (laps - 1) * shift for v in levels] + tail
    final = tail[-1] if tail else laps * shift
    return (phase + count * jobs) % period, (
        count, final, area, min(extrema), pos, max(extrema), pos)


def validate(result, expected, identity):
    if expected is None:
        assert result is None, "mutator must return None"
        return
    assert type(result) is tuple and len(result) == 2
    phase, contribution = result
    assert type(phase) is int and type(contribution) is Box
    data = contribution.fields
    assert type(data) is tuple and len(data) == len(EMPTY)
    assert all(type(a) is type(b) for a, b in zip(data, expected[1]))
    assert (phase, data) == expected, ((phase, data), expected)
    if expected[1] == EMPTY:
        assert contribution is identity


def audit(base, factory, name, rows, width, period, stream):
    source = tuple(Box(item) for item in rows)
    scan, join, zero = callbacks(period)
    args = (source, scan, join, zero)
    original = base(*args, width=width, states=period)
    candidate = factory(base, *args, width=width, states=period)
    current, plain = list(source), list(rows)
    saved, counts = [], Counter()
    for step, action in enumerate(stream, 1):
        op, args = action[0], action[1:]
        counts[op] += 1
        if op == "query":
            lo, hi, q = args
            expected = literal(plain, range(lo, hi), q, period)
        elif op == "repeat":
            expected = repeated(plain, *args, period)
        elif op == "replace":
            edits = []
            for index, pair in args[0]:
                if pair is not None:
                    current[index] = Box(pair)
                    plain[index] = pair
                edits.append((index, current[index]))
            args = (tuple(edits),)
            expected = None
        else:
            assert op == "clear"
            expected = None
        for label, obj in (("base", original), ("candidate", candidate)):
            try:
                result = getattr(obj, op)(*args)
                validate(result, expected, zero)
            except Exception as exc:
                raise AssertionError((name, step, label, action, str(exc))) from exc
            if expected is not None:
                saved.append((label, step, result, expected))
    del obj, original, candidate
    assert tuple(box.fields for box in source) == rows
    for label, step, result, expected in saved:
        try:
            validate(result, expected, zero)
        except Exception as exc:
            raise AssertionError((name, step, label, "saved reply")) from exc
    print(name, dict(counts), "retained", len(saved))
    return sum(counts.values())


def ordinary():
    rng = Random(1)
    rows = tuple((40 if i % 11 == 0 else 0, rng.randrange(1, 7)) for i in range(83))
    actions = [("replace", ()), ("query", 0, 0, 2), ("repeat", 0, 0, 4)]
    for t in range(36):
        start = rng.randrange(20)
        end = rng.randrange(50, 84)
        q = rng.randrange(5)
        actions.append(("query", start, end, q))
        actions.append(("repeat", t % 9, 1 + t % 12, q))
        if t % 4 == 0:
            actions.append(("replace", ((end-1, (15, t % 7)),)))
        if t % 13 == 0:
            actions.append(("clear",))
        actions.append(("query", 0, len(rows), 0))
    return rows, actions


def adversarial(period):
    # Width 13 gives three-item tiles. The last block holds one item.
    rows = tuple((8 if i % 3 else 0, 1 + i % 6) for i in range(105))
    actions = [("query", 0, 105, 0)]
    for t, pos in enumerate((47, 48, 12, 13, 95, 96, 104, 0)):
        q = t % period
        for lo, hi in ((17, 78), (17, 80), (17, 83), (17, 75), (17, 77),
                       (16, 77), (15, 91), (14, 94), (15, 95), (16, 104)):
            actions.append(("query", lo, hi, q))
        actions.append(("repeat", pos, 30, q))
        actions.append(("repeat", pos, 31, q))
        actions.append(("replace", ((pos, None), (pos, (50, 1)),
                                    (pos, (t, t + 2)), (pos, None))))
        actions.extend((("query", 17, 77, q), ("query", 0, 105, 0),
                        ("query", 16, 104, q), ("repeat", pos, 31, q)))
    actions.append(("clear",))
    for pos in range(15, 29):
        for count in (2**62 - 2, 2**62 - 1, 2**62, 2**63 - 1):
            actions.append(("repeat", pos, count, pos % period))
    actions.extend((("repeat", 15, 2**63 - 1, 15 % period),
                    ("replace", tuple((i, (0, 2)) for i in range(0, 105, 2))),
                    ("query", 0, 105, 0), ("query", 1, 104, 0),
                    ("repeat", 16, 2**63 - 1, 16 % period),
                    ("clear",), ("query", 1, 104, 0)))
    return rows, actions


def churn():
    # At grain one, vary the entrance phase at the same cut. The first
    # two ends force the prefix cache to grow from a previously longer span.
    rows = tuple((8 if i % 5 == 0 else 0, 1 + i % 3) for i in range(193))
    actions = []
    for phase in range(13):
        for lo, hi in ((1, 193), (1, 192), (0, 192), (0, 193), (2, 171), (3, 171)):
            actions.append(("query", lo, hi, phase))
    for pos in (127, 128, 192):
        actions.extend((("replace", ((pos, (17, 5)),)),
                        ("query", 0, 193, 0), ("query", 1, 192, 12)))
    return rows, actions


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    base = load("original", sys.argv[1]).Interval
    factory = load("subject", sys.argv[2]).make
    rows, actions = ordinary()
    count = audit(base, factory, "ordinary", rows, 12, 5, actions)
    for period in (1, 7):
        rows, actions = adversarial(period)
        count += audit(base, factory, "adverse-" + str(period), rows, 13, period, actions)
    rows, actions = churn()
    count += audit(base, factory, "churn", rows, 4, 13, actions)
    print("PASS", count, "operations per engine. No mismatch observed.")


if __name__ == "__main__":
    main()
