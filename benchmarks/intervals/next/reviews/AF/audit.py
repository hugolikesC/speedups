"""Differential audit for editable text layout and visible token previews."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value compared, displayed or modified")

    __eq__ = __ne__ = __lt__ = __bool__ = __repr__ = forbidden
    __setattr__ = __delattr__ = __iter__ = forbidden


LIMIT = 23
EMPTY = Opaque((0, 0, 0, None, None, 0))


def layout(piece, offset, column):
    assert type(piece) is tuple and piece
    letters = lines = ordinal_sum = 0
    first = last = None
    for j, token in enumerate(piece):
        width = token.value
        letters += width
        column += width + (column != 0)
        if column > LIMIT:
            column = width
            if lines == 0:
                first = offset + j
            last = offset + j
            lines += 1
            ordinal_sum += j
    return column, Opaque((len(piece), letters, lines, first, last, ordinal_sum))


def combine(left, right):
    n, c, a, f, g, x = left.value
    m, d, b, h, i, y = right.value
    return Opaque((n + m, c + d, a + b, f if a else h, i if b else g, x + y + n*b))


def visible(piece, offset, state):
    assert type(piece) is tuple and piece
    marks = tuple((i, w.value) for i, w in enumerate(piece, offset) if w.value)
    return 0, Opaque(marks) if marks else None


def append(left, right):
    if left is None:
        return right
    if right is None:
        return left
    return Opaque(left.value + right.value)


def render(words, positions, column):
    """Literal line construction, independent of the aggregate join."""
    line = "." * column
    breaks = []
    letters = 0
    for j, i in enumerate(positions):
        word = "x" * words[i]
        letters += len(word)
        trial = " ".join((line, word)) if line else word
        if len(trial) <= LIMIT:
            line = trial
        else:
            breaks.append(j)
            line = word
    first = positions[breaks[0]] if breaks else None
    last = positions[breaks[-1]] if breaks else None
    return len(line), (len(positions), letters, len(breaks), first, last, sum(breaks))


def identical_words(width, index, count, column):
    """Closed form for runs, including counts too large to materialize."""
    stride = 1 + width
    capacity = (LIMIT + 1) // stride
    room = (LIMIT - column) // stride if column else capacity
    if count <= room:
        end = column + stride * count - int(column == 0 and count > 0)
        return end, (count, width * count, 0, None, None, 0)
    rows, tail = divmod(count - room - 1, capacity)
    wraps = rows + 1
    ordinal_sum = wraps * room + capacity * rows * wraps // 2
    return (tail + 1) * stride - 1, (count, count * width, wraps, index, index, ordinal_sum)


def exact(x, y):
    if type(x) is not type(y):
        return False
    if type(x) is tuple:
        return len(x) == len(y) and all(exact(a, b) for a, b in zip(x, y))
    return x == y


def verify(got, want, identity, context):
    if want is None:
        assert got is None, context
        return
    assert type(got) is tuple and len(got) == 2, context
    state, box = got
    assert box is None or type(box) is Opaque, context
    if identity:
        assert box is identity[0], context
    decoded = state, None if box is None else box.value
    assert exact(decoded, want), (context, decoded, want)


def replay(base, factory, name, initial, width, wrapping, actions):
    items = tuple(map(Opaque, initial))
    args = (items, layout, combine, EMPTY) if wrapping else (items, visible, append, None)
    options = dict(states=LIMIT + 1 if wrapping else 1, width=width)
    engines = (base(*args, **options), factory(base, *args, **options))
    words = list(initial)
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for number, (method, *params) in enumerate(actions, 1):
        counts[method] += 1
        want, identity = None, None
        if method == "replace":
            edits = []
            for pos, value in params[0]:
                words[pos] = value
                edits.append((pos, Opaque(value)))
            inputs = (tuple(edits),)
        elif method == "clear":
            inputs = ()
        else:
            i, j, state = inputs = tuple(params)
            size = j if method == "repeat" else j - i
            if not size:
                identity = (args[-1],)
            if method == "repeat" and wrapping:
                want = identical_words(words[i], i, j, state)
                if j < 128:
                    assert exact(want, render(words, (i,) * j, state))
            else:
                positions = range(i, j) if method == "query" else (i,) * j
                if wrapping:
                    want = render(words, positions, state)
                else:
                    want = 0, tuple((p, words[p]) for p in positions if words[p]) or None

        for source, engine in zip(("reference", "candidate"), engines):
            context = name, source, number, method, params
            reply = getattr(engine, method)(*inputs)
            verify(reply, want, identity, context)
            if want is not None:
                saved.append((reply, want, identity, context))
    del engines, engine
    assert tuple(w.value for w in items) == initial
    for record in saved:
        verify(*record)
    print(name, counts, "saved replies checked", len(saved))


def ordinary():
    draw = Random(1).random
    for t in range(36):
        start = int(draw() * 26)
        end = min(53, start + 15 + int(draw() * 28))
        column = int(draw() * 24)
        yield "query", start, end, column
        yield "query", max(0, start - 3), min(53, end + 5), column
        yield "repeat", start, int(draw() * 51), column
        yield "replace", ((end - 1, 1 + int(draw() * 12)),)
        yield "query", start, end, column
        if t % 12 == 11:
            yield "clear",


def runs():
    # Change complete laps and partial tails independently, including shrinkage.
    for size in (0, 1, 4, 5, 6, 7, 12, 13, 43, 45, 45, 49, 6, 39, 40,
                 2**62 + 3, 2**62 + 4, 2**63 - 1, 2**63 - 2, 27):
        yield "repeat", 7, size, 2
    for state in range(LIMIT + 1):
        yield "repeat", 7, 155 + state, state
        yield "query", 1, 37, state
    yield "repeat", 7, 2**63 - 1, 2
    yield "replace", ((7, 10), (7, 3), (7, 23))
    yield "repeat", 7, 2**63 - 1, 2
    yield "clear",
    yield "repeat", 7, 2**63 - 1, 2
    yield "replace", ((7, 1),)
    yield "repeat", 7, 2**63 - 1, 2


def pinned():
    # Thirteen blocks. The last contains exactly one token.
    yield "query", 0, 49, 0
    yield "repeat", 22, 7, 0
    yield "replace", ((5, 11), (19, 5), (28, 10), (45, 3))
    yield "query", 0, 49, 0
    for p in (0, 22, 48, 3):
        for value in (0, 6, 2, 9):
            yield "replace", ((p, 5), (p, value))
            yield "query", 0, 49, 0
            yield "repeat", p, 11, 0
        yield "query", 1, 48, 0
        yield "replace", ((p, 6), (p, 12))
        yield "query", 0, 49, 0
    for count in (4, 5):
        yield "replace", tuple((4*i, 0) for i in range(count))
        yield "query", 0, 49, 0
    yield "clear",
    yield "replace", ()
    yield "query", 0, 49, 0
    yield "replace", ((48, 2),)
    yield "replace", ((48, 7),)
    yield "query", 0, 49, 0
    for lo in range(12):
        for hi in range(38, 50):
            yield "query", lo, hi, 0
    yield "replace", ((1, 1), (48, 1))
    yield "query", 0, 49, 0
    yield "query", 49, 49, 0
    yield "repeat", 48, 0, 0


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    original = load("original", sys.argv[1]).Interval
    candidate = load("candidate", sys.argv[2]).make
    draw = Random(2).random
    text = tuple(1 + int(draw() * 11) for _ in range(53))
    replay(original, candidate, "editor", text, 5, True, ordinary())
    replay(original, candidate, "runs", (3,) * 37, 3, True, runs())
    replay(original, candidate, "preview", (0,) * 49, 4, False, pinned())
    replay(original, candidate, "empty", (), 5, True,
           (("query", 0, 0, 23), ("replace", ()), ("clear",), ("query", 0, 0, 3)))
    print("PASS")
