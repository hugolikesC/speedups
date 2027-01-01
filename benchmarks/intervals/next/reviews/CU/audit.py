"""Replay source-mapped printer layout against two reviewed interval modules."""

import importlib.util
from random import Random
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, data):
        object.__setattr__(self, "data", data)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on opaque data")

    __eq__ = __lt__ = __bool__ = __iter__ = __setattr__ = forbidden


EMPTY = (0, 0, 0, 0, None, None)


def scanner(columns):
    def scan(piece, offset, column):
        if type(piece) is not tuple or not piece or type(offset) is not int or type(column) is not int:
            raise AssertionError("invalid scanner slice")
        cells = weight = moment = 0
        first = None
        for i, glyph in enumerate(piece, offset):
            v = glyph.data
            delta = v if v > 0 else -v - column % (-v)
            last = (i, column, delta, v < 0)
            if first is None:
                first = last
            weight += i + 1
            moment += (i + 1) * cells
            cells += delta
            column = (column + delta) % columns
        return column, Opaque((cells, len(piece), weight, moment, first, last))
    return scan


def join(left, right):
    x, a, u, m, f, g = left.data
    y, b, v, n, h, j = right.data
    return Opaque((x + y, a + b, u + v, m + n + x * v, f if a else h, j if b else g))


def layout(words, columns, lo, hi, start):
    """Reconstruct unwrapped pen coordinates, without using scan or join."""
    if lo == hi:
        return start, EMPTY
    pen = [start]
    for v in words[lo:hi]:
        x = pen[-1]
        pen.append(x + v if v > 0 else (x // abs(v) + 1) * abs(v))

    def mark(j):
        return lo + j, pen[j] % columns, pen[j+1] - pen[j], words[lo+j] < 0

    count = hi - lo
    weight = count * (lo + hi + 1) // 2
    moment = sum((pen[j] - start) * (lo + j + 1) for j in range(count))
    return pen[-1] % columns, (pen[-1] - start, count, weight, moment, mark(0), mark(count-1))


def copies(words, columns, i, n, start):
    """After the first tab all repeated advances are exactly one tab stop."""
    if n == 0:
        return start, EMPTY
    tab, step = words[i] < 0, abs(words[i])
    first = step - start % step if tab else step
    cells = first + (n - 1) * step
    moment = (i + 1) * ((n - 1) * first + (n - 1) * (n - 2) // 2 * step)
    last = step if n > 1 else first
    a = (i, start, first, tab)
    b = (i, (start + cells - last) % columns, last, tab)
    return (start + cells) % columns, (cells, n, n * (i + 1), moment, a, b)


def exact(value, expected, where):
    if type(value) is not type(expected):
        raise AssertionError((where, type(value), type(expected)))
    if type(value) is tuple:
        if len(value) != len(expected):
            raise AssertionError((where, len(value), len(expected)))
        for x, y in zip(value, expected):
            exact(x, y, where)
    elif value != expected:
        raise AssertionError((where, value, expected))


class Replay:
    def __init__(self, modules, title, words, columns, width):
        self.title, self.words, self.columns = title, list(words), columns
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)
        self.saved = []
        self.tokens = {}
        self.empty = Opaque(EMPTY)
        args = tuple(map(self.token, words)), scanner(columns), join, self.empty
        base, make = modules
        self.engines = (base(*args, states=columns, width=width),
                        make(base, *args, states=columns, width=width))

    def token(self, value):
        if value < 0 and self.columns % abs(value):
            raise ValueError("tab spacing must divide the line length")
        if value not in self.tokens:
            self.tokens[value] = Opaque(value)
        return self.tokens[value]

    def check(self, reply, expected, where):
        if expected is None:
            exact(reply, None, where)
            return
        if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Opaque:
            raise AssertionError((where, "invalid reply shape"))
        if expected[1] is EMPTY and reply[1] is not self.empty:
            raise AssertionError((where, "lost supplied identity"))
        exact((reply[0], reply[1].data), expected, where)

    def send(self, method, *args):
        self.counts[method] += 1
        expected = None
        if method == "query":
            expected = layout(self.words, self.columns, *args)
        elif method == "repeat":
            expected = copies(self.words, self.columns, *args)
        elif method == "replace":
            edits, = args
            for i, v in edits:
                self.words[i] = v
            args = (tuple((i, self.token(v)) for i, v in edits),)
        for name, engine in zip(("reference", "candidate"), self.engines):
            where = self.title, sum(self.counts.values()), method, name
            try:
                answer = getattr(engine, method)(*args)
            except Exception as error:
                raise AssertionError((where, "operation raised")) from error
            self.check(answer, expected, where)
            if expected is not None:
                self.saved.append((answer, expected, where))

    def finish(self):
        for record in self.saved:
            self.check(*record)
        print(self.title, self.counts, "retained replies", len(self.saved))


def ordinary(modules):
    rng = Random(1)
    alphabet = (1, 1, 1, 2, 3, -4, -8, -12)
    words = [rng.choice(alphabet) for _ in range(97)]
    run = Replay(modules, "Form preview", words, 48, 6)
    send = run.send
    for page in range(32):
        q = rng.randrange(48)
        lo, hi = sorted((rng.randrange(98), rng.randrange(98)))
        send("query", lo, hi, q)
        send("query", 0, 97, q)
        i = rng.randrange(97) if page % 4 == 0 else 17 + page % 3
        send("repeat", i, rng.randrange(50), q)
        send("replace", ((i, rng.choice(alphabet)), (i, rng.choice(alphabet))))
        send("query", 0, 97, q)
        if page in (9, 21):
            send("clear")
    run.finish()


def adversarial(modules):
    words = [1 + i % 3 for i in range(131)]
    words[47] = -4
    run = Replay(modules, "Moving boundaries", words, 64, 7)
    send = run.send
    send("query", 0, 131, 0)
    # Open and close a cycle from different phases of the same tab.
    huge = (1 << 63) - 1
    for q, n in ((1, 3), (32, 17), (1, 4), (1, 8), (1, 9), (1, 24), (1, 25),
                 (1, huge), (1, huge), (1, 5), (1, 3), (0, 0)):
        send("repeat", 47, n, q)
    for i in range(30):
        send("repeat", i, huge - i, 5)
    send("repeat", 47, huge, 1)

    # Repeated edit sites include both ends. Change the state entering each gap.
    for v in (5, 7, 6, 9):
        send("replace", tuple((p, v) for p in (0, 14, 70, 130)))
        send("query", 1, 130, v)
        for q in range(20):
            send("query", 0, 131, q)

    # Edit adjacent positions with a partial read before the next full one.
    for p in (15, 13, 16, 71, 69, 129, 1, 47):
        send("replace", ((p, -8), (p, 10)))
        send("query", p - 1, p + 1, 5)
        send("replace", ((p, 10), (p, -4)))
        send("repeat", p, huge, 1)
        send("query", 0, 131, 1)
    # Accumulate 65 changed positions without issuing a whole-range query.
    for a, b in ((0, 32), (32, 64), (64, 65)):
        send("replace", tuple((i, 11) for i in range(a, b)))
        send("query", max(1, a), 131, a % 64)
    send("replace", ())
    send("query", 0, 131, 3)
    send("clear")
    send("query", 0, 131, 3)
    send("query", 131, 131, 63)
    run.finish()


def folds(modules):
    # The one-column variant makes each range independent of incoming state.
    run = Replay(modules, "Single column", [1, 2, -1] * 171, 1, 2)
    send = run.send
    for width in (512, 256, 128, 64, 32, 16, 8):
        for a in range(0, 512, width):
            send("query", a, a + width, 0)
    # Cross the exact-reply limit and revisit the first span before writing.
    send("query", 1, 513, 0)
    send("query", 2, 513, 0)
    send("query", 0, 512, 0)
    for i in (0, 512, 256):
        send("query", 1, 513, 0)
        send("replace", ((i, 5),))
        send("query", 1, 513, 0)
        send("repeat", i, 19, 0)
        send("clear")
    run.finish()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python3 -B audit.py interval.py candidate.py")
    modules = load("interval_reference", sys.argv[1]).Interval, load("audited", sys.argv[2]).make
    ordinary(modules)
    adversarial(modules)
    folds(modules)
    print("PASS. Finite traces only. Other state graphs and edit schedules remain unchecked.")
