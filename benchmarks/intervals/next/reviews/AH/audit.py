"""Check queue summaries against direct replay and a closed form for long runs."""

from collections import Counter
import importlib.util
import sys


class Box:
    """Opaque immutable job or summary. Only application code reads value."""

    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque object used as a key, condition or operand")

    __setattr__ = __delattr__ = __bool__ = forbidden
    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = forbidden


def units(job):
    return job.value if type(job) is Box else job


def scanner(rotating):
    def scan(piece, offset, state):
        if (type(piece) is not tuple or not piece or type(offset) is not int
                or offset < 0 or type(state) is not int
                or not 0 <= state < (29 if rotating else 1)):
            raise AssertionError("invalid scanner arguments")
        n = work = latency = 0
        for i, job in enumerate(piece, offset):
            if job is None:
                continue
            size = units(job)
            last = i, state, size
            if not n:
                first = last
            n += 1
            work += 1 + size + i % 5 + state
            latency += work
            if rotating:
                state = state - 1 if state >= 7 else (state + 1 + size) % 7
        return state, Box((n, work, latency, first, last)) if n else None
    return scan


def join(a, b):
    if a is None:
        return b
    if b is None:
        return a
    n, x, t, first, _ = a.value
    m, y, u, _, last = b.value
    return Box((n + m, x + y, t + u + m * x, first, last))


def replay(data, indices, state, rotating):
    """Expand visits. Each duration contributes to all later completion times."""
    records = []
    durations = []
    for i in indices:
        if data[i] is None:
            continue
        size = units(data[i])
        records.append((i, state, size))
        durations.append(state + i % 5 + size + 1)
        if rotating:
            if state < 7:
                state = (state + (size + 1) % 7) % 7
            else:
                state -= 1
    n = len(records)
    if not n:
        return state, None
    latency = sum(k * cost for k, cost in enumerate(reversed(durations), 1))
    return state, (n, sum(durations), latency, records[0], records[-1])


def run_formula(job, i, count, start):
    """Group rotating visits by residue after setup, even for a fixed point."""
    if job is None or count == 0:
        return start, None
    size = units(job)
    setup = max(0, start - 6)

    def phase(t):
        if t < setup:
            return start - t
        return (min(start, 6) + (t - setup) * (1 + size)) % 7

    work = latency = 0
    for t in range(min(count, setup + 7)):
        copies = 1 if t < setup else 1 + (count - 1 - t) // 7
        duration = 1 + size + i % 5 + phase(t)
        work += copies * duration
        latency += duration * (copies * (count - t) - 7 * copies * (copies - 1) // 2)
    first = i, start, size
    last = i, phase(count - 1), size
    return phase(count), (count, work, latency, first, last)


def same(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(
            same(x, y) for x, y in zip(actual, expected))
    return actual == expected


def verify(result, expected):
    if expected is None:
        if result is not None:
            raise AssertionError("mutator must return None")
        return
    if type(result) is not tuple or len(result) != 2:
        raise AssertionError("answer must be a plain pair")
    q, value = result
    if value is not None and type(value) is not Box:
        raise AssertionError("wrong summary type")
    plain = q, None if value is None else value.value
    if not same(plain, expected) or (value is None) != (expected[1] is None):
        raise AssertionError(f"expected {expected!r}, received {plain!r}")


def ordinary(n):
    yield "replace", ()
    yield "query", n, n
    for r in range(8):
        # The same edges straddle different groups of seven slots.
        yield "query", 1, n - 1
        yield "query", 3, n - 1
        yield "query", 3, n
        yield "query", 8, 22
        yield "query", 14, 28
        yield "query", 0, n
        yield "repeat", 8, 13
        yield "replace", ((8, True if r % 2 == 0 else 1), (19, Box(4)),
                          (19, None), (n - 1, Box(r + 1)))
        yield "repeat", 8, 13
        yield "query", 8, 9
        yield "query", 0, n
        yield "query", 1, n - 1
        yield "query", 3, n - 1
        yield "query", n - 6, n
        yield "replace", ((7 * r + 4, Box(10 + r)),)
        yield "query", 1, n
        yield "query", 3, n
        yield "query", 0, n
        if r in (2, 6):
            yield "replace", tuple((j, Box(r + j)) for j in range(0, n, 14))
            yield "query", 0, n
            yield "query", 3, n
        if r in (3, 7):
            yield "clear",
            yield "query", 0, n


def adverse(n):
    p = 69
    limit = (1 << 63) - 1
    yield "repeat", p, 9, 20
    yield "repeat", p, 21, 20
    yield "repeat", p, 9, 28
    for q in range(28, -1, -1):
        # From a rotating phase, five times the difference gives the
        # distance to phase six when the stride is three modulo seven.
        d = q - 6 if q >= 6 else (5 * (6 - q)) % 7
        for count in (0, 1, 8, 9, max(0, d - 1), d, d + 1,
                      d + 7 * (q + 2), limit - q, limit):
            yield "repeat", p, count, q
    for i in range(n):
        yield "repeat", (p + i) % n, 11, i % 29
    yield "repeat", p, limit, 28
    for job in (Box(6), None, True, 1, Box(2)):
        for q in (22, 0, 13, 22):
            yield "query", 2, n - 1, q
            yield "query", 3, n - 1, q
            yield "query", 3, n, q
        yield "replace", ((128, Box(3)), (p, Box(4)), (127, job), (p, job))
        yield "query", 2, n - 1, 22
        yield "query", 3, n, 13
        yield "query", p, p, 28
        yield "repeat", p, limit, 28
        yield "repeat", p, 25, 28
        yield "repeat", p, 1, 6
        yield "clear",
        yield "repeat", p, limit, 28
        yield "query", 3, n, 13


def audit(base, make, rotating):
    stream, n, width, states = (adverse, 137, 5, 29) if rotating else (ordinary, 145, 7, 1)
    data = [None if i // width % 5 in (2, 3) else Box(i % 8 + 1) for i in range(n)]
    data[8], data[69] = 1, Box(2)
    items = tuple(data)
    args = items, scanner(rotating), join, None
    engines = (("base", base(*args, width=width, states=states)),
               ("candidate", make(base, *args, width=width, states=states)))
    saved = []
    counts = Counter()
    for step, (op, *params) in enumerate(stream(n), 1):
        counts[op] += 1
        expected = None
        if op == "replace":
            for i, job in params[0]:
                data[i] = job
        elif op in ("query", "repeat"):
            i, end = params[:2]
            q = params[2] if len(params) == 3 else 0
            if op == "query":
                expected = replay(data, range(i, end), q, rotating)
            elif rotating:
                expected = run_formula(data[i], i, end, q)
                if end < 512 and not same(expected, replay(data, [i] * end, q, True)):
                    raise AssertionError(f"formula disagrees with replay at step {step}")
            else:
                expected = replay(data, [i] * end, q, False)
        for name, engine in engines:
            where = f"{stream.__name__} {name} step {step} {op}"
            try:
                actual = getattr(engine, op)(*params)
                verify(actual, expected)
            except Exception as error:
                raise AssertionError(f"{where} failed") from error
            if expected is not None:
                saved.append((where, actual, expected))
    for where, actual, expected in saved:
        try:
            verify(actual, expected)
        except Exception as error:
            raise AssertionError(f"{where} changed after later operations") from error
    print(f"{stream.__name__} PASS per engine {sum(counts.values())} operations "
          f"{dict(counts)} saved answers rechecked {len(saved) // 2}")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    _, original, subject = sys.argv
    base = load("original", original).Interval
    make = load("subject", subject).make
    audit(base, make, False)
    audit(base, make, True)
    print("Scope limited to two deterministic queue histories and successful callbacks.")
