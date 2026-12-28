"""Compare two trusted interval engines with independent print layout calculations."""

from collections import Counter
from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


HEIGHT = 13
MAX_COUNT = (1 << 63) - 1


@dataclass(frozen=True, eq=False, slots=True)
class Opaque:
    value: tuple
    __hash__ = None

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on opaque value")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __bool__ = forbidden


def strip(tag, height, fresh=False):
    return Opaque((tag, height, fresh))


def preview(piece, offset, row):
    """A trace preserves the absolute job slot and the incoming sheet row."""
    assert type(piece) is tuple and piece
    proof = []
    for pos, item in enumerate(piece, offset):
        tag, height, fresh = item.value
        gap = HEIGHT - row if fresh and row else 0
        proof.append((pos, tag, row, gap, height, fresh))
        row = (row + gap + height) % HEIGHT
    return row, Opaque(tuple(proof))


def append(left, right):
    return Opaque(left.value + right.value)


def totals(piece, offset, row):
    """Compact contribution for very large repeat counts."""
    assert type(piece) is tuple and piece
    fed = moment = slots = 0
    for i, item in enumerate(piece):
        _, height, fresh = item.value
        step = height + ((-row) % HEIGHT if fresh else 0)
        row = (row + step) % HEIGHT
        fed += step
        moment += i * step
        slots += offset + i
    return row, Opaque((len(piece), fed, moment, slots))


def combine(left, right):
    n, a, u, x = left.value
    m, b, v, y = right.value
    return Opaque((n + m, a + b, u + v + n * b, x + y))


def oracle(data, op, args, compact):
    if op in ("clear", "replace"):
        return None
    first, limit, incoming = args
    if compact and op == "repeat":
        # The first feed may differ. Every subsequent feed has equal length.
        _, height, fresh = data[first].value
        gap = (HEIGHT - incoming) % HEIGHT if fresh and limit else 0
        later = ((height + HEIGHT - 1) // HEIGHT) * HEIGHT if fresh else height
        fed = height + gap + (limit - 1) * later if limit else 0
        return ((incoming + fed) % HEIGHT,
                (limit, fed, later * (limit * (limit - 1) // 2), first * limit))

    slots = range(first, limit) if op == "query" else (first,) * limit
    cursor = incoming
    trace = []
    for pos in slots:
        tag, h, fresh = data[pos].value
        before = cursor
        if fresh:
            cursor = ((cursor + HEIGHT - 1) // HEIGHT) * HEIGHT
        trace.append((pos, tag, before % HEIGHT, cursor - before, h, fresh))
        cursor += h
    if compact:
        moment = sum(i * (entry[3] + entry[4]) for i, entry in enumerate(trace))
        return cursor % HEIGHT, (len(trace), cursor - incoming, moment, sum(slots))
    return cursor % HEIGHT, tuple(trace)


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def verify(result, expected, context):
    if expected is None:
        good = result is None
    else:
        good = (type(result) is tuple and len(result) == 2 and type(result[1]) is Opaque
                and exact((result[0], result[1].value), expected))
    if not good:
        raise AssertionError((context, "expected", expected, "received", result))


class Audit:
    def __init__(self, modules, title, items, width, compact=False):
        base, candidate = modules
        self.title, self.compact = title, compact
        self.data = list(items)
        self.counts = Counter()
        self.saved = []
        callbacks = (totals, combine, Opaque((0, 0, 0, 0))) if compact else (
            preview, append, Opaque(()))
        args = (items, *callbacks)
        self.engines = (
            ("base", base(*args, width=width, states=HEIGHT)),
            ("candidate", candidate.make(base, *args, width=width, states=HEIGHT)),
        )

    def call(self, op, *args):
        expected = oracle(self.data, op, args, self.compact)
        self.counts[op] += 1
        for source, engine in self.engines:
            context = self.title, source, op, self.counts[op], args
            result = getattr(engine, op)(*args)
            verify(result, expected, context)
            if expected is not None:
                self.saved.append((result, expected, context))
        if op == "replace":
            for pos, value in args[0]:
                self.data[pos] = value

    def finish(self):
        self.engines = ()
        for record in self.saved:
            verify(*record)
        print(self.title, *(self.counts[k] for k in ("query", "repeat", "replace", "clear")),
              len(self.saved))


def ordinary(modules):
    draw = Random(1).randrange
    items = tuple(strip(i, 1 + draw(9), i % 11 == 0) for i in range(53))
    check = Audit(modules, "ordinary", items, 6)
    call = check.call
    call("query", 0, 53, 0)
    for revision in range(20):
        p = 20 if revision % 5 else draw(53)
        call("replace", ((p, strip(100 + revision, 1 + draw(12))),))
        call("query", 0, 53, 0)
        call("repeat", p, draw(16), draw(HEIGHT))
        left = draw(44)
        call("query", left, left + draw(54 - left), draw(HEIGHT))
        call("query", 0, 53, 0)
        if revision in (8, 16):
            call("clear")
    check.finish()


def adversarial(modules):
    # Nine blocks, a clipped final block and no forced breaks to erase a bad state.
    shared = strip(2, 3)
    check = Audit(modules, "gap-edits", (shared,) * 67, 8)
    call = check.call
    call("query", 1, 66, 0)
    call("query", 9, 67, 12)
    call("query", 0, 67, 2)
    for rev in range(8):
        # Repeated sparse changes include adjacent slots across a block boundary.
        call("replace", tuple((p, strip(100 * rev + p, 1 + (rev + p) % 12))
                              for p in (0, 7, 8, 66)))
        call("repeat", 7, 19, 4)
        call("query", 9, 66, 1)
        call("query", 0, 67, 2)
        call("query", 0, 67, 11)
        call("query", 8, 67, 0)

    # Replace inside a formerly fixed gap, read it, then edit a hot slot before
    # the next full query. The combined dirty set must outlive the partial read.
    call("replace", ((33, shared), (33, strip(703, 9))))
    call("query", 9, 66, 1)
    call("replace", ((7, shared), (7, strip(704, 8)), (7, shared)))
    call("query", 0, 67, 11)
    call("repeat", 7, 19, 4)
    call("query", 0, 67, 2)
    call("replace", tuple((i, strip(800 + i, 2)) for i in range(0, 67, 8)))
    call("query", 0, 67, 2)
    for j, p in enumerate((31, 32, 31, 32, 63, 64, 65, 66, 65)):
        call("replace", ((p, strip(900 + j, j + 1)),))
        call("query", 0, 67, 5)
        call("query", 6, 67, j)
    call("replace", ())
    call("query", 67, 67, 12)
    call("clear")
    call("query", 0, 67, 5)
    check.finish()


def long_runs(modules):
    check = Audit(modules, "roll-totals", tuple(strip(i, 1 + i % 13)
                                              for i in range(23)), 4, True)
    call = check.call
    for i in range(23):
        call("repeat", i, MAX_COUNT - i, i % HEIGHT)
    for n in range(70):
        call("repeat", 11, n, 12)
    for fresh in (True, False):
        call("replace", ((11, strip(40, 7)), (11, strip(41, 16, fresh))))
        for n in (0, 1, 2**31 - 1, 2**62, MAX_COUNT):
            call("repeat", 11, n, 12)
        call("query", 0, 23, 12)
        call("query", 2, 23, 0)
        call("repeat", 0, MAX_COUNT, 0)
        call("clear")
        call("repeat", 11, MAX_COUNT, 12)
    check.finish()


def boundaries(modules):
    # A full read after sparse edits, with the final leaf empty, exact or clipped.
    for n, width in ((0, 3), (1, 1), (5, 8), (8, 1), (16, 4), (17, 4)):
        job = tuple(strip(i, i + 1) for i in range(n))
        check = Audit(modules, f"size-{n}", job, width)
        call = check.call
        call("query", 0, n, 12)
        call("replace", ())
        if n:
            for turn in range(4):
                p = n - 1 if turn < 3 else 0
                call("replace", ((p, strip(turn, 2, True)), (p, strip(turn, 5))))
                call("query", 1, n, turn)
                call("query", 0, n, turn)
                call("repeat", p, 2, turn)
        call("clear")
        call("query", 0, n, 0)
        check.finish()


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    modules = load("original", sys.argv[1]).Interval, load("candidate", sys.argv[2])
    print("case queries repeats replacements clears saved_replies_both_engines")
    ordinary(modules)
    adversarial(modules)
    long_runs(modules)
    boundaries(modules)
    print("All checked replies and retained values matched the independent oracle.")
