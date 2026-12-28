"""Differential checks for two previously inspected interval modules."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def forbidden(self, *args):
        raise AssertionError("opaque object inspected")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __str__ = __repr__ = __bool__ = __iter__ = __len__ = __getitem__ = forbidden


def wrap(value):
    return Opaque((value,))


def read(item):
    return tuple.__getitem__(item, 0)


def exact(x, y):
    if type(x) is not type(y):
        return False
    if type(x) is tuple:
        return len(x) == len(y) and all(exact(a, b) for a, b in zip(x, y))
    return x == y


def check_pair(answer, expected, unit):
    if expected is None:
        if answer is not None:
            raise AssertionError("mutator did not return None")
        return
    if type(answer) is not tuple or len(answer) != 2 or type(answer[1]) is not Opaque:
        raise AssertionError("wrong reply shape or contribution type")
    got = answer[0], read(answer[1])
    if not exact(got, expected):
        raise AssertionError(("expected", expected, "received", got))
    if expected[1] == read(unit) and answer[1] is not unit:
        raise AssertionError("lost the supplied identity on an empty read")


class Test:
    def __init__(self, base, make, items, scan, join, unit, width, states):
        self.unit = unit
        args = tuple(map(wrap, items)), scan, join, unit
        self.engines = (base(*args, width=width, states=states),
                        make(base, *args, width=width, states=states))
        self.saved = []
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)

    def call(self, op, args, expected=None):
        self.counts[op] += 1
        actual_args = args
        if op == "replace":
            actual_args = (tuple((i, wrap(x)) for i, x in args[0]),)
        for name, engine in zip(("reference", "candidate"), self.engines):
            try:
                result = getattr(engine, op)(*actual_args)
                check_pair(result, expected, self.unit)
            except Exception as exc:
                raise AssertionError((name, sum(self.counts.values()), op, args)) from exc
            if expected is not None:
                self.saved.append((result, expected))

    def finish(self, name):
        self.engines = ()
        for result, expected in self.saved:
            check_pair(result, expected, self.unit)
        print(name, self.counts, "retained replies", len(self.saved))


def proofs(base, make, cards, seed):
    # Proofread a catalog as running copy or as individual product cards.
    rng = Random(seed)
    words = ["w" * rng.randrange(1, 12) for _ in range(80 if cards else 133)]
    states = 1 if cards else 41

    def scan(piece, offset, used):
        if type(piece) is not tuple or not piece:
            raise AssertionError("invalid scan input")
        tokens = []
        for i, token in enumerate(piece, offset):
            word = read(token)
            start = used + (1 + (i % 5 == 0) if used else 0)
            new_line = cards or not word or start + len(word) > 40
            if new_line:
                start = 0
            tokens.append((i, word, start, new_line))
            used = 0 if cards else start + len(word)
        return used, wrap(tuple(tokens))

    def join(a, b):
        return wrap(read(a) + read(b))

    test = Test(base, make, words, scan, join, wrap(()), 3 if cards else 2, states)

    def run(op, *args):
        if op == "replace":
            for i, word in args[0]:
                words[i] = word
            test.call(op, args)
        elif op == "clear":
            test.call(op, args)
        else:
            a, b, q = args
            indices = range(a, b) if op == "query" else [a] * b
            # Build actual strings one word at a time, bypassing scan and join.
            line = " " * q
            transcript = []
            for i in indices:
                word = words[i]
                gap = ("  " if i % 5 == 0 else " ") if line else ""
                trial = line + gap + word
                broken = cards or word == "" or len(trial) > 40
                line = word if broken else trial
                transcript.append((i, word, len(line) - len(word), broken))
                if cards:
                    line = ""
            test.call(op, args, (len(line), tuple(transcript)))

    n = len(words)
    run("query", 0, n, 0)
    run("replace", ())
    if cards:
        # 27 leaves. Cross the wrap in heap leaf numbering and the short end.
        for p in (0, 65, 66, 79, 30, 3):
            for suffix in ("A", "", "BCD"):
                run("replace", ((p, "obsolete"), (p, suffix)))
                run("query", 0, n, 0)
                run("repeat", p, 7, 0)
                run("query", 1, n - 1, 0)
        run("replace", tuple((i, "bulk") for i in range(0, n, 3)))
        run("query", 0, n, 0)
    # Extend and shrink around the same internal split, then reuse a flank.
    for q in (0, states - 1):
        for lo, hi in ((0, 128), (5, 118), (17, 97), (18, 120),
                       (17, 118), (0, 97), (19, 124), (5, 124)):
            run("query", lo, min(hi, n - 1), q)
    if not cards:
        # Cross the exact-query cache limit while keeping the seam at 64.
        # Short left pieces keep distinct entry columns visible on the right.
        for q in range(17):
            for hi in (128, 103, 74, 117):
                for lo in (63, 62, 60, 61):
                    run("query", lo, hi, q)
        run("query", 63, 128, 0)
    for k in range(32):
        if k in (11, 23):
            run("clear")
        i = rng.randrange(n)
        edits = ((i, "old"), (n - 1 - i, "new"), (i, "x" * rng.randrange(9)))
        run("repeat", i, 10, 0)
        run("replace", edits)
        run("repeat", i, 10, 0)
        start = rng.randrange(n + 1)
        run("query", start, rng.randrange(start, n + 1), rng.randrange(states))
        run("query", 0, n, rng.randrange(states))
    run("query", n, n, states - 1)
    run("repeat", n - 1, 0, states - 1)
    run("clear")
    run("query", 0, n, 0)
    test.finish("cards" if cards else "catalog")


def cycle_test(base, make):
    # A feed-in path, a second path entering midway, multiple cycle entrances
    # and a fixed point. The two plans differ only on a replacement.
    route = (1, 2, 3, 4, 5, 6, 7, 8, 4, 10, 2, 7, 12)
    unit = wrap((0, (), ()))

    def scan(piece, offset, q):
        log = []
        for i, item in enumerate(piece, offset):
            machine = read(item)
            log.append((i, machine, q))
            q = route[q] if machine else 0
        return q, wrap((len(log), tuple(log[:6]), tuple(log[-6:])))

    def join(a, b):
        n, left, end = read(a)
        m, start, right = read(b)
        return wrap((n + m, (left + start)[:6], (end + right)[-6:]))

    test = Test(base, make, (1, 1, 0), scan, join, unit, 1, len(route))

    def repeat(i, machine, q, count):
        # Every route here has reached a five-step cycle or a fixed point
        # after four transitions. Read only the explicitly requested samples.
        def at(t):
            if t >= 4:
                t = 4 + (t - 4) % 5
            state = q
            for _ in range(t):
                state = route[state] if machine else 0
            return state

        head = tuple((i, machine, at(t)) for t in range(min(6, count)))
        tail = tuple((i, machine, at(t)) for t in range(max(0, count - 6), count))
        test.call("repeat", (i, count, q), (at(count), (count, head, tail)))

    # Start the cached cycle at style 7, then approach it through a tail.
    repeat(1, 1, 7, 23)
    repeat(1, 1, 2, 15)
    for q in (9, 0, 10, 1, 3, 11, 4, 5, 6, 7, 8, 12, 2):
        for count in (0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 13, 26, 2**40 + 3, 2**63 - 1):
            repeat(1, 1, q, count)
    for count in range(27, 120):
        repeat(1, 1, 9, count)
    repeat(1, 1, 0, 2**63 - 1)
    for machine in (0, 1, 0, 1):
        test.call("replace", (((1, 1), (1, machine)),))
        repeat(0, 1, 9, 107)
        repeat(1, machine, 9, 107)
        repeat(1, machine, 11, 2**63 - 1)
    test.call("clear", ())
    repeat(1, 1, 9, 107)
    test.finish("cycles")


def main(reference, candidate):
    base = load("reference_interval", reference).Interval
    make = load("audited_interval", candidate).make
    proofs(base, make, False, 1)
    proofs(base, make, True, 2)
    cycle_test(base, make)
    empty = Test(base, make, (), lambda piece, offset, q: (q, wrap(piece)),
                 lambda a, b: wrap(read(a) + read(b)), wrap(()), 1, 1)
    empty.call("query", (0, 0), (0, ()))
    empty.finish("empty")
    print("PASS")


if __name__ == "__main__":
    main(*sys.argv[1:])
