"""Differential audit for editable label print queues, Python 3.10+."""

from collections import Counter
import importlib.util
import sys


STATES = 41  # remaining labels, 0 through 40
MAX_COUNT = (1 << 63) - 1


class Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def _deny(self, *args):
        raise AssertionError("unexpected operation on an opaque value")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = _deny
    __bool__ = __len__ = __iter__ = __getitem__ = _deny


class Job(Opaque):
    __slots__ = ()


class Metrics(Opaque):
    __slots__ = ()


def fields(value):
    return tuple.__getitem__(value, slice(None))


# Each job needs one uninterrupted strip. Loading a roll on demand
# consumes 11 ticks plus a tick per leftover label removed.
def scan(piece, offset, state):
    if type(piece) is not tuple or not piece:
        raise AssertionError("invalid scan piece")
    elapsed = completion = waste = 0
    for pos, job in enumerate(piece, offset):
        need, roll = fields(job)
        if state < need:
            elapsed += 11 + state
            waste += state
            state = roll
        state -= need
        elapsed += need + 1 + pos % 7
        completion += elapsed
    return state, Metrics((len(piece), elapsed, completion, waste))


def join(left, right):
    if left is None:
        return right
    if right is None:
        return left
    a, t, c, w = fields(left)
    b, u, d, x = fields(right)
    return Metrics((a + b, t + u, c + d + b * t, w + x))


def direct(data, positions, stock):
    """Reconstruct individual durations, then weight by jobs still waiting."""
    durations = []
    waste = 0
    for i in positions:
        demand, capacity = fields(data[i])
        stock -= demand
        ticks = 1 + i % 7 + demand
        if stock < 0:
            discard = stock + demand
            waste += discard
            ticks += discard + 11
            stock = capacity - demand
        durations.append(ticks)
    if not durations:
        return stock, None
    n = len(durations)
    total = sum((n - j) * d for j, d in enumerate(durations))
    return stock, (n, sum(durations), total, waste)


def repeated(job, index, n, stock):
    """Sum reload delays by their known job numbers, even at 63 bits."""
    if not n:
        return stock, None
    demand, capacity = fields(job)
    normal = demand + 1 + index % 7
    elapsed = n * normal
    completion = elapsed * (n + 1) // 2
    first, remnant = divmod(stock, demand)
    if n <= first:
        return stock - demand * n, (n, elapsed, completion, 0)

    per_roll, later_scrap = divmod(capacity, demand)
    remaining = n - first
    later, last = divmod(remaining - 1, per_roll)
    waste = remnant + later * later_scrap
    elapsed += 11 * (1 + later) + waste
    completion += remaining * (11 + remnant)
    weight = remaining * later - per_roll * later * (later + 1) // 2
    completion += weight * (11 + later_scrap)
    return capacity - (last + 1) * demand, (n, elapsed, completion, waste)


def ordinary(items):
    n = len(items)
    yield "query", 0, n
    yield "query", n, n, 40
    yield "replace", ()
    for j in range(18):
        i = 2 + (j * 7) % (n - 8)
        s = (13 * j) % STATES
        count = (0, 1, 4, 9, 18, 53)[j % 6]
        yield "query", i - 1, i + 6, s
        yield "repeat", i, count, s
        yield "repeat", i, 3
        yield "query", 1, n - 2, s
        yield "replace", ((i, Job((j % 5 + 1, 19))), (i + 1, items[i]))
        yield "repeat", i, count, s
        yield "query", 1, n - 2, s
        if j % 4 == 0:
            yield "clear",
        yield "query", 0, n, s


def adversarial(items):
    i = 9
    n = len(items)
    yield "query", 0, n, 40
    yield "query", 0, n, 39
    # With demand 2 and roll size 17, starting at 40 takes 25
    # jobs to reach 7. The walk from 7 itself has period eight.
    for s, k in ((40, 24), (39, 18), (40, 13), (7, MAX_COUNT),
                 (40, 20), (40, 21), (40, 23), (38, 26), (40, 25),
                 (40, 24), (40, 26), (40, 33), (40, MAX_COUNT)):
        yield "repeat", i, k, s
    for s in range(STATES):
        for k in (0, 1, 6, 7, 8, 9, 17, 41):
            yield "repeat", i, k, s

    # Distinct complete circuit counts force turnover in both product
    # and exact reply tables while retaining one common starting phase.
    for j in range(1, 521):
        yield "repeat", i, (1 << 62) + (j << 21) + 8 * j + j % 8, 7
    yield "repeat", i, MAX_COUNT, 7
    yield "repeat", i, 24, 40
    yield "repeat", i, 18, 39
    yield "repeat", i + 1, 18, 39
    yield "query", 0, n, 40

    # Force the same short fallback as before the edit, with a new demand.
    yield "replace", ((i, Job((1, 17))),)
    yield "repeat", i, 24, 40
    yield "repeat", i, 18, 39
    # Change the edited item to a fixed point.
    # Keep its neighbor, including its original absolute scan position.
    yield "replace", ((i, Job((4, 23))), (i + 1, items[i]), (i, Job((6, 7))))
    for _ in range(2):
        yield "repeat", i, 18, 39
        yield "repeat", i, MAX_COUNT, 7
        yield "repeat", i + 1, 18, 39
        yield "query", 0, n, 40
        yield "clear",
    yield "replace", ((i, items[i]),)
    yield "repeat", i, MAX_COUNT, 7
    for p in range(n):
        yield "repeat", p, 43, 11
    yield "repeat", i, MAX_COUNT, 7
    yield "replace", tuple((p, Job((3, 22))) for p in range(0, n, 5))
    yield "query", 1, n - 1
    yield "repeat", 10, 43, 11
    yield "clear",
    yield "query", 1, n - 1


def verify(reply, expected, context):
    if expected is None:
        if reply is not None:
            raise AssertionError((context, "expected None", reply))
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[0]) is not int:
        raise AssertionError((context, "wrong pair or state type", reply))
    state, value = reply
    if value is not None:
        if type(value) is not Metrics:
            raise AssertionError((context, "wrong contribution type", type(value)))
        value = fields(value)
        if any(type(field) is not int for field in value):
            raise AssertionError((context, "wrong metric type", value))
    if (state, value) != expected:
        raise AssertionError((context, "expected", expected, "got", (state, value)))


def run(base, make, stream, items):
    engines = (("candidate", make(base, items, scan, join, None, width=5, states=STATES)),
               ("base", base(items, scan, join, None, width=5, states=STATES)))
    data = list(items)
    counts = Counter()
    saved = []
    for number, op in enumerate(stream(items), 1):
        name, *args = op
        counts[name] += 1
        expected = None
        if name == "replace":
            for i, job in args[0]:
                data[i] = job
        elif name in ("query", "repeat"):
            a, b = args[:2]
            state = args[2] if len(args) == 3 else 0
            if name == "query":
                expected = direct(data, range(a, b), state)
            else:
                expected = repeated(data[a], a, b, state)
                if b <= 100 and expected != direct(data, [a] * b, state):
                    raise AssertionError(("oracle disagreement", number, op))
        for label, engine in engines:
            context = (stream.__name__, number, label, op)
            try:
                result = getattr(engine, name)(*args)
            except Exception as exc:
                raise AssertionError((context, "unexpected exception")) from exc
            verify(result, expected, context)
            if expected is not None:
                saved.append((result, expected, context))
    for result, expected, context in saved:
        verify(result, expected, ("saved", context))
    print(stream.__name__, sum(counts.values()), "operations per engine",
          dict(counts), len(saved), "saved replies rechecked across both engines")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(base_path, candidate_path):
    base = load("interval", base_path).Interval
    make = load("candidate", candidate_path).make
    run(base, make, ordinary, tuple(Job((1 + p % 6, 10 + p % 28)) for p in range(53)))
    run(base, make, adversarial, (Job((2, 17)),) * 207)
    print("PASS for these two label queues only. No performance measurement.")


if __name__ == "__main__":
    main(*sys.argv[1:])
