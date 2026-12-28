"""Differential audit of label placement on sheets and rolls."""

import importlib.util
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ("value",)

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value used outside the callback contract")

    __hash__ = None
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __setattr__ = __delattr__ = __bool__ = __repr__ = forbidden


def scanner(columns):
    def scan(piece, offset, state):
        if type(piece) is not tuple or not piece:
            raise AssertionError("scanner needs a nonempty tuple")
        records = []
        for i, item in enumerate(piece, offset):
            code, marked, copies = item.value
            wraps, end = divmod(state + copies, columns)
            records.append((i, code, marked, state, copies, wraps))
            state = end
        return state, Opaque(tuple(records))
    return scan


def join(left, right):
    # Runs are grouped by source position, never by product code.
    a, b = left.value, right.value
    if not a:
        return right
    if not b:
        return left
    if a[-1][0] != b[0][0]:
        return Opaque(a + b)
    x, y = a[-1], b[0]
    merged = x[:4] + (x[4] + y[4], x[5] + y[5])
    return Opaque(a[:-1] + (merged,) + b[1:])


def oracle(rows, columns, start, stop, state, repeating):
    # Use cumulative label positions, independent of scan and join.
    position = state
    output = []
    indices = (start,) if repeating and stop else () if repeating else range(start, stop)
    for i in indices:
        code, marked, copies = rows[i]
        total = copies * stop if repeating else copies
        end = position + total
        output.append((i, code, marked, position % columns, total,
                       end // columns - position // columns))
        position = end
    return position % columns, tuple(output)


def verify(reply, expected, context):
    end, records = expected
    if not (type(reply) is tuple and len(reply) == 2
            and type(reply[0]) is int and reply[0] == end
            and type(reply[1]) is Opaque):
        raise AssertionError((context, "wrong result type or outgoing state", end))
    got = reply[1].value
    if type(got) is not tuple or len(got) != len(records):
        raise AssertionError((context, "wrong record container or length", len(records)))
    for i, (actual, want) in enumerate(zip(got, records)):
        if (type(actual) is not tuple or actual != want or
                any(type(a) is not type(b) for a, b in zip(actual, want))):
            raise AssertionError((context, "record", i, "expected", want, "got", actual))


class Audit:
    def __init__(self, base, make, columns):
        self.columns = columns
        self.rows = [(i % 41, i % 3 == 0, 1 + i % 8) for i in range(657)]
        self.items = [Opaque(row) for row in self.rows]
        args = tuple(self.items), scanner(columns), join, Opaque(())
        self.engines = (("original", base(*args, width=128, states=columns)),
                        ("candidate", make(base, *args, width=128, states=columns)))
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)
        self.saved = []

    def call(self, method, *args):
        self.counts[method] += 1
        step = sum(self.counts.values())
        if method in ("query", "repeat"):
            expected = oracle(self.rows, self.columns, *args, method == "repeat")
        for name, engine in self.engines:
            context = (self.columns, name, step, method)
            result = getattr(engine, method)(*args)
            if method in ("query", "repeat"):
                verify(result, expected, context)
                self.saved.append((result, expected, context))
            elif result is not None:
                raise AssertionError((context, "expected None"))

    def edit(self, *updates):
        batch = []
        for index, raw in updates:
            if raw is not None:
                self.items[index] = Opaque(raw)
                self.rows[index] = raw
            batch.append((index, self.items[index]))
        self.call("replace", tuple(batch))

    def finish(self, title):
        self.engines = ()
        for got, expected, context in reversed(self.saved):
            verify(got, expected, context)
        print(title, self.counts, "saved replies", len(self.saved))


def sheets(base, make):
    a = Audit(base, make, 7)
    q = a.call
    a.edit()
    q("query", 657, 657, 6)
    q("repeat", 127, 0, 5)
    # Same right interval, different states at the cut. A left edit
    # changes the incoming column without changing the right-hand items.
    for lo, hi, state in ((48, 176, 0), (49, 176, 0), (48, 183, 0), (48, 176, 5)):
        q("query", lo, hi, state)
    q("repeat", 127, 37, 2)
    a.edit((127, None), (127, (17, True, 3)), (127, (17, False, 9)))
    q("query", 48, 176, 0)
    q("repeat", 127, 37, 2)
    for index in (47, 48, 127, 128, 175, 176):
        a.edit((index, (index, True, 5)))
        q("query", 48, 176, 0)
        q("query", 48, 183, 4)
    q("clear")
    for state in range(7):
        for lo, hi in ((0, 657), (39, 657), (128, 640), (113, 562)):
            q("query", lo, hi, state)
    # Dense edits, a clipped final leaf, then sparse duplicate corrections.
    a.edit((0, (6, False, 8)), (256, (4, True, 3)), (656, (8, True, 4)))
    q("query", 0, 657, 2)
    q("query", 128, 657, 2)
    for count in (1, 2, 31, 32, 33, 2**63 - 1):
        q("repeat", 656, count, 6)
    a.edit((656, (4, True, 5)), (656, (4, False, 6)))
    q("repeat", 656, 2**63 - 1, 6)
    q("query", 128, 657, 2)
    q("clear")
    q("query", 0, 657, 2)
    q("repeat", 656, 33, 0)
    a.finish("sheets")


def roll(base, make):
    a = Audit(base, make, 1)
    q = a.call
    # Exhaust both-side miss credits. A one-step slide then leaves
    # [217, 313) as the reusable center of [201, 329).
    for i in range(16):
        q("query", i, i + 100, 0)
    for lo in (200, 201, 202):
        q("query", lo, lo + 128, 0)
    for index in (216, 313):
        a.edit((index, (3, True, 11)))
        q("query", 202, 330, 0)
    # Force recent-answer turnover without moving that center. Invalidate
    # its first item before depleting the renewed credits.
    for i in range(1025):
        lo = i // 2
        q("query", lo, lo + 9 + i % 2, 0)
    a.edit((217, (41, True, 13)), (217, (42, False, 7)))
    for i in range(16):
        q("query", i, i + 100, 0)
    for lo in (202, 203, 204):
        q("query", lo, lo + 128, 0)
    a.edit((314, (11, True, 3)))
    q("query", 204, 332, 0)
    q("repeat", 314, 255, 0)
    a.edit(*((310 + i, (3, False, i + 2)) for i in range(9)))
    q("repeat", 314, 255, 0)
    q("query", 204, 332, 0)
    q("clear")
    for size in (0, 1, 8, 9, 47, 48, 95, 96, 255, 256, 257):
        q("query", 63, 63 + size, 0)
    a.finish("roll")


if __name__ == "__main__":
    base = load("reference", sys.argv[1]).Interval
    make = load("subject", sys.argv[2]).make
    sheets(base, make)
    roll(base, make)
