"""Differential checks for two reviewed, local interval modules."""

from importlib.util import module_from_spec, spec_from_file_location
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def blocked(self, *args):
        raise AssertionError("unexpected operation on an opaque value")

    __setattr__ = __delattr__ = __bool__ = __repr__ = blocked
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = blocked


EMPTY = Opaque(())
MAX = (1 << 63) - 1


def equal(a, b):
    if type(a) is not type(b):
        return False
    if type(b) is tuple:
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


def verify(reply, expected, where):
    if expected is None:
        assert reply is None, where
        return
    assert type(reply) is tuple and len(reply) == 2 and type(reply[1]) is Opaque, where
    actual = reply[0], reply[1].value
    if not equal(actual, expected):
        raise AssertionError(f"{where} expected {expected!r}, received {actual!r}")


def exercise(modules, name, raw, width, states, scan, join, oracle, script):
    base, make = modules
    items = tuple(Opaque(x) for x in raw)
    data = list(raw)

    def checked_scan(piece, offset, state):
        assert type(piece) is tuple and piece
        assert type(offset) is int and 0 <= offset <= len(raw) - len(piece)
        assert type(state) is int and 0 <= state < states
        return scan(piece, offset, state)

    args = items, checked_scan, join, EMPTY
    engines = (base(*args, width=width, states=states),
               make(base, *args, width=width, states=states))
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []

    def call(op, *args):
        counts[op] += 1
        expected = None
        if op == "replace":
            for i, new in args:
                data[i] = new
            # Restoring an original item can reuse that exact input object.
            edits = tuple((i, items[i] if new is raw[i] else Opaque(new))
                          for i, new in args)
            args = (edits,)
        elif op != "clear":
            expected = oracle(data, op, *args)
        for source, engine in zip(("original", "candidate"), engines):
            where = (name, sum(counts.values()), source, op)
            try:
                reply = getattr(engine, op)(*args)
            except Exception as exc:
                raise AssertionError(f"{where} raised {type(exc).__name__}") from exc
            verify(reply, expected, where)
            if expected is not None:
                if (op == "query" and args[0] == args[1]) or (op == "repeat" and not args[1]):
                    assert reply[1] is EMPTY, where
                saved.append((reply, expected, where))

    script(call, len(raw), width)
    for reply, expected, where in saved:
        verify(reply, expected, where + ("retained",))
    assert equal(tuple(x.value for x in items), raw)
    print(name, *(f"{k}={v}" for k, v in counts.items()), f"saved={len(saved)}")
    return sum(counts.values())


# A print manifest lists the original slot, stock, duplex flag and copy count.
def tickets(items, offset, state):
    rows = tuple((i, *item.value, 1) for i, item in enumerate(items, offset)
                 if item.value is not None)
    return state, Opaque(rows) if rows else EMPTY


def concatenate(left, right):
    a, b = left.value, right.value
    if not a or not b:
        return left if a else right
    if a[-1][:3] == b[0][:3]:
        run = (*a[-1][:3], a[-1][3] + b[0][3])
        return Opaque(a[:-1] + (run,) + b[1:])
    return Opaque(a + b)


def manifest(data, op, start, end, state=0):
    if op == "repeat":
        job = data[start]
        return state, () if job is None or not end else ((start, job[0], job[1], end),)
    rows = []
    for i in range(start, end):
        if data[i] is not None:
            stock, duplex = data[i]
            rows.append((i, stock, duplex, 1))
    return state, tuple(rows)


def ordinary(call, n, w):
    for left in (0, 4, 11, w, 15):
        for right in (n - 1, n, n - 8, n - 3):
            call("query", left, right)
    call("replace")
    call("replace", (0, None))
    call("query", 0, n - 1)
    call("replace", (0, (8, True)), (0, None))
    call("query", 0, n - 1)
    for j in range(19):
        pos = (j * 17 + 3) % n
        call("query", max(0, pos - w), min(n, pos + w + 1))
        call("repeat", pos, j)
        job = (j % 5, j % 2 == 0)
        call("replace", (pos, None), ((pos + w) % n, None), (pos, job))
        call("repeat", pos, j)
        call("query", 0, n)
        if j % 6 == 5:
            call("clear")
    call("query", n, n)


def seams(call, n, w):
    call("query", 0, n)
    for edge in (16 * w, n - 1):
        p, q = edge - 1, edge if w > 1 else edge - 1
        # Same bounds twice, then distinct bounds within one block width.
        for a, b in ((p, q), (p, q), (p, p), (q, q), (0, 0), (p, p), (q, q)):
            call("replace", (a, (3, True)), (b, None), (a, (7, False)))
            call("query", 0, n)
            call("query", max(0, p - 2), min(n, q + 2))
            call("repeat", q, 65)
        for _ in range(2):
            # A fresh change can still produce the same empty contribution.
            call("replace", (p, (23, True)), (p, None), (q, None))
            call("query", 0, n)
        # Leave the edited region, with two pending batches before the read.
        call("replace", (n - 3, (11, True)))
        call("replace", (0, (12, False)))
        call("query", 0, n)
        call("clear")
        call("query", 0, n)
    # Clear with a deferred change on the last leaf, clipped for w > 1.
    for stock in (17, 18):
        call("replace", (n - 1, (stock, True)))
        call("query", 0, n)
    call("clear")
    for start in (1, 2, 3, 4, 1):
        call("query", start, n)
    call("query", 0, n)
    call("replace", *((i, (i, False)) for i in range(0, n, w)))
    call("query", 0, n)
    call("replace", (3, (0, False)))
    for j in range(76):
        call("repeat", 3, (1 << 61) + ((1 + j // 4) << 6) + j % 4)
    call("repeat", 3, MAX)
    call("replace", (3, None))
    call("repeat", 3, MAX)


# A finite test fixture with feeder states and a five-position carousel.
def wheel(items, offset, state):
    first, ticks = state, 0
    for i, item in enumerate(items, offset):
        last = state
        code = item.value + i
        ticks += 2 * (code + state) + 1
        if state >= 7:
            state -= 2
        elif state >= 5:
            state = (state + code) % 5
        else:
            state = (state + 1 + code % 4) % 5
    return state, Opaque((min(256, len(items)), ticks % 128, first, last))


def append_readings(left, right):
    a, b = left.value, right.value
    if not a or not b:
        return left if a else right
    fields = min(256, a[0] + b[0]), (a[1] + b[1]) % 128, a[2], b[3]
    return left if fields == a else Opaque(fields)


def simulate(data, op, start, end, state=0):
    # After saturation, 640 more visits make 128 complete turns, preserving
    # the dial, the endpoint and the final visited position.
    length = end if op == "repeat" else end - start
    if not length:
        return state, ()
    visits = length
    if op == "repeat" and visits > 256:
        visits = 256 + (visits - 256) % 640
    first, dial = state, 0
    for j in range(visits):
        i = start if op == "repeat" else start + j
        last = state
        delta = i + data[i]
        dial = (dial + 1 + 2 * (delta + last)) % 128
        if last < 5:
            state = (last + 1 + delta % 4) % 5
        else:
            state = (last + delta) % 5 if last < 7 else last - 2
    return state, (min(256, length), dial, first, last)


def residuals(call, n, w):
    for code in (0, 3):
        call("replace", (4, 1), (4, code))
        for state in (8, 0, 6, 2, 7, 1, 3, 4, 5):
            call("query", 2, n, state)
            for k in (0, 4, 9, 10, 319, 320, 321, 639, 640, 641, 1279, 1280, 1281,
                      MAX, 1287, 1901, MAX - 2, (1 << 61) + 617):
                call("repeat", 4, k, state)
            call("query", n, n, state)
    call("clear")
    call("repeat", 4, MAX, 8)
    call("query", 0, n, 7)


def main(original_path, candidate_path):
    modules = load("original", original_path).Interval, load("tested", candidate_path).make
    jobs = tuple(None if i % 9 == 0 else (i % 5, bool(i % 3)) for i in range(93))
    total = exercise(modules, "print", jobs, 7, 1, tickets, concatenate, manifest, ordinary)
    for width in (1, 3, 7):
        sparse = tuple((i, False) if i % 11 == 0 else None for i in range(35 * width + 1))
        total += exercise(modules, f"seam-{width}", sparse, width, 1,
                          tickets, concatenate, manifest, seams)
    total += exercise(modules, "carousel", tuple(range(23)), 3, 9,
                      wheel, append_readings, simulate, residuals)
    print(f"PASS, {total} calls per engine. Selected valid histories only.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Run python3 -B audit.py interval.py candidate.py with assertions enabled")
    main(*sys.argv[1:])
