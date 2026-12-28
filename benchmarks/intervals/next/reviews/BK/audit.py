"""Audit ordered conveyor loads. Supply interval.py and candidate.py in that order."""

import importlib.util
from random import Random
import sys

MAX = (1 << 63) - 1


class Opaque:
    __slots__ = ("raw",)
    __hash__ = None

    def __init__(self, raw):
        object.__setattr__(self, "raw", raw)

    def forbidden(self, *args):
        raise AssertionError("opaque operand inspected or modified")

    __setattr__ = __delattr__ = __bool__ = __repr__ = __iter__ = forbidden
    __lt__ = __le__ = __gt__ = __ge__ = __eq__ = __ne__ = forbidden


def join(a, b):
    if a is None:
        return b
    if b is None:
        return a
    count, mass, moment = a.raw
    n, m, z = b.raw
    return Opaque((count + n, mass + m, moment + z + count * m))


def scan(piece, offset, state):
    assert type(piece) is tuple and piece
    load = None
    for location, item in enumerate(piece, offset):
        state, weight = item.raw[state]
        if weight:
            load = join(load, Opaque((1, weight + location % 7, 0)))
    return state, load


def literal(rows, positions, state):
    # Expand the actual packages, independent of the reduction callbacks.
    boxes = []
    for i in positions:
        state, weight = rows[i][state]
        if weight:
            boxes.append(weight + i % 7)
    return state, boxes


def moment(boxes):
    return sum(x * weight for x, weight in enumerate(boxes))


def expected(rows, kind, args):
    a, b, state = args
    if kind == "query" or b <= 256:
        visits = range(a, b) if kind == "query" else [a] * b
        state, boxes = literal(rows, visits, state)
        values = (len(boxes), sum(boxes), moment(boxes)) if boxes else None
        return state, values

    # Only the fixed adversarial machine uses large counts. Nine steps
    # reach a five-phase wheel. Check its period before using the formula.
    start, head = literal(rows, [a] * 9, state)
    check, lap = literal(rows, [a] * 5, start)
    assert start == check
    copies, rest = divmod(b - 9, 5)
    end, tail = literal(rows, [a] * rest, start)
    offset = len(head) + copies * len(lap)
    n = offset + len(tail)
    total = sum(head) + copies * sum(lap) + sum(tail)
    # Sum the arithmetic progression of starting positions of the laps.
    shifts = copies * len(head) + len(lap) * copies * (copies - 1) // 2
    z = moment(head) + copies * moment(lap) + shifts * sum(lap)
    z += moment(tail) + offset * sum(tail)
    return end, (n, total, z) if n else None


def unpack(pair):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    state, result = pair
    if result is None:
        return state, None
    assert type(result) is Opaque and type(result.raw) is tuple
    assert len(result.raw) == 3 and all(type(x) is int for x in result.raw)
    return state, result.raw


class Audit:
    def __init__(self, name, modules, items, states, width):
        base, factory = modules
        self.name = name
        self.rows = [x.raw for x in items]
        args = items, scan, join, None
        self.engines = (base(*args, states=states, width=width),
                        factory(base, *args, states=states, width=width))
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)
        self.saved = []

    def call(self, kind, *args):
        self.counts[kind] += 1
        step = sum(self.counts.values())
        if kind == "replace":
            for i, item in args[0]:
                self.rows[i] = item.raw
        read = kind in ("query", "repeat")
        want = expected(self.rows, kind, args) if read else None
        for source, obj in zip(("reference", "candidate"), self.engines):
            reply = getattr(obj, kind)(*args)
            if read:
                actual = unpack(reply)
                if actual != want:
                    raise AssertionError((self.name, source, step, kind, args, want, actual))
                self.saved.append((reply, want, source, step))
            elif reply is not None:
                raise AssertionError((self.name, source, step, kind, "expected None"))

    def finish(self):
        self.engines = ()
        for reply, want, source, step in self.saved:
            if unpack(reply) != want:
                raise AssertionError((self.name, source, step, "saved answer changed"))
        print(self.name, self.counts, "saved replies", len(self.saved))
        return sum(self.counts.values())


def ordinary(modules, seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def command():
        return Opaque(tuple((pick(6), pick(20)) for _ in range(6)))

    items = tuple(command() for _ in range(23))
    audit = Audit("ordinary-" + str(seed), modules, items, 6, 4)
    call = audit.call
    call("replace", ())
    call("query", 23, 23, 5)
    for turn in range(14):
        s, pos = pick(6), pick(23)
        lo, hi = sorted((pick(24), pick(24)))
        n = pick(38)
        call("query", 0, 23, s)
        call("query", lo, hi, s)
        call("repeat", pos, n, s)
        call("replace", ((pos, command()), (pick(23), items[0]), (pos, command())))
        call("repeat", pos, n, s)
        call("query", lo, hi, s)
        call("query", 0, 23, s)
        if turn % 4 == 2:
            call("clear")
            call("query", 0, 23, s)
    return audit.finish()


def wheel(states, stride):
    rows = []
    for s in range(states):
        if s < 5:
            dest = (s + stride) % 5
        elif s < 13:
            dest = s - 1
        elif s == 127:
            dest = 12
        else:
            dest = (s + stride) % 5
        rows.append((dest, (3 * s + stride) % 17))
    return Opaque(tuple(rows))


def collisions(modules, states):
    same = wheel(states, 1)
    audit = Audit("collisions-" + str(states), modules, (same,) * 51, states, 5)
    call = audit.call

    def ranges():
        for s in (127, 0, 2, 12, states - 1):
            for lo, hi in ((0, 51), (1, 51), (3, 12), (3, 13), (5, 50), (49, 51)):
                call("query", lo, hi, s)

    ranges()
    # Cross the recent-reply limit, then revisit the first key after an edit.
    for s in range(33):
        call("query", 5, 51, s)
    call("query", 5, 51, 0)
    # Check the arithmetic oracle against literal expansion for a full wheel
    # plus a partial final lap, including an approach from outside the wheel.
    for s in (2, 127):
        last, boxes = literal(audit.rows, [2] * 257, s)
        direct = last, (len(boxes), sum(boxes), moment(boxes))
        assert expected(audit.rows, "repeat", (2, 257, s)) == direct
    # Same opaque object, different offsets, same bank at 128 states.
    for pos in (2, 18, 34, 50, 2):
        call("repeat", pos, MAX, 2)
        # The long approach enters the wheel at a different phase.
        for length in (MAX, MAX - 70, MAX - 35, MAX, 127, 128, 129, 11, 12, 13, 0, 1):
            call("repeat", pos, length, 127)

    other = wheel(states, 2)
    call("replace", ((18, other), (50, other), (50, same), (50, other)))
    call("query", 5, 51, 0)
    call("repeat", 2, MAX, 127)
    call("repeat", 50, MAX, 127)
    ranges()
    call("replace", ((50, other), (50, same), (4, other), (5, other)))
    call("repeat", 50, MAX, 127)
    ranges()
    call("clear")
    call("repeat", 50, MAX, 127)
    ranges()
    return audit.finish()


def empty_products(modules):
    skip = Opaque(((0, 0),))
    load = Opaque(((0, 19),))
    audit = Audit("empty-products", modules, (skip,) * 17, 1, 3)
    call = audit.call
    for item in (skip, load, skip):
        call("replace", ((16, item),))
        call("query", 0, 17, 0)
        call("query", 1, 17, 0)
        call("query", 0, 17, 0)
        call("repeat", 16, MAX, 0)
        call("repeat", 16, MAX - 14, 0)
    call("clear")
    call("query", 10, 10, 0)
    return audit.finish()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    modules = (load("baseline", sys.argv[1]).Interval, load("subject", sys.argv[2]).make)
    count = sum(ordinary(modules, seed) for seed in (1, 2))
    count += sum(collisions(modules, states) for states in (128, 129))
    count += empty_products(modules)
    print("PASS", count, "operations per implementation. Bounded examples only.")


if __name__ == "__main__":
    main()
