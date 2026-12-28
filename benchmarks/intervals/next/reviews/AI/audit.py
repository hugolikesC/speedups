"""Differential checks for two forms of editable document layout."""

import importlib.util
import sys
from collections import Counter
from random import Random

MAX_COUNT = (1 << 63) - 1
COLUMNS = 19


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Box:
    """An immutable, unhashable item or summary with no comparison protocol."""

    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("unsupported operation on opaque value")

    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = forbidden
    __setattr__ = __delattr__ = __bool__ = __iter__ = __getitem__ = forbidden


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def verify(reply, expected, where):
    if expected is None:
        if reply is not None:
            raise AssertionError((where, "expected None", type(reply)))
        return
    if type(reply) is not tuple or len(reply) != 2:
        raise AssertionError((where, "expected a pair", type(reply)))
    state, summary = reply
    if expected[1] is not None:
        if type(summary) is not Box:
            raise AssertionError((where, "expected Box", type(summary)))
        summary = summary.value
    elif summary is not None:
        raise AssertionError((where, "expected empty style", type(summary)))
    if not exact((state, summary), expected):
        raise AssertionError((where, "got", (state, summary), "expected", expected))


def replay(base, make, name, raw, width, states, scan, join, unit, oracle, trace):
    items = tuple(map(Box, raw))
    config = dict(width=width, states=states)
    engines = (("reference", base(items, scan, join, unit, **config)),
               ("candidate", make(base, items, scan, join, unit, **config)))
    model = list(raw)
    saved = []
    counts = Counter()
    for step, (op, *args) in enumerate(trace, 1):
        counts[op] += 1
        expected = None
        if op == "replace":
            edits, = args
            for pos, value in edits:
                model[pos] = value
            args = (tuple((i, Box(v)) for i, v in edits),)
        elif op != "clear":
            expected = oracle(model, op, *args)
        for label, engine in engines:
            where = (name, step, op, label)
            try:
                reply = getattr(engine, op)(*args)
                verify(reply, expected, where)
            except Exception:
                print("Failure at", where, "calls through failure", dict(counts))
                raise
            if expected is not None:
                saved.append((reply, expected, where))

    for reply, expected, where in saved:
        verify(reply, expected, ("saved", *where))
    print(name, "calls per engine", sum(counts.values()), dict(counts),
          "saved replies per engine", len(saved) // 2)


# A line wraps immediately before the first glyph that would overflow.
def flow_scan(piece, offset, col):
    wraps = moment = 0
    first = last = None
    for j, glyph in enumerate(piece):
        if col + glyph.value > COLUMNS:
            col = 0
            if not wraps:
                first = offset + j
            last = offset + j
            wraps += 1
            moment += j
        col += glyph.value
    return col, Box((len(piece), wraps, moment, first, last))


def flow_join(a, b):
    length, count, moment, first, last = a.value
    size, more, weight, begin, end = b.value
    return Box((length + size, count + more, moment + weight + more * length,
                first if count else begin, end if more else last))


def layout(model, positions, state):
    space = COLUMNS - state
    breaks = []
    for distance, pos in enumerate(positions):
        if model[pos] > space:
            breaks.append((distance, pos))
            space = COLUMNS
        space -= model[pos]
    first = breaks[0][1] if breaks else None
    last = breaks[-1][1] if breaks else None
    return COLUMNS - space, (len(positions), len(breaks),
                             sum(d for d, _ in breaks), first, last)


def flow_expected(model, op, i, n, state=0):
    if op == "query":
        return layout(model, range(i, n), state)
    # Repeated identical glyphs give an arithmetic progression of line breaks.
    w = model[i]
    fit, per_line = (COLUMNS - state) // w, COLUMNS // w
    if n <= fit:
        result = state + n * w, (n, 0, 0, None, None)
    else:
        full, extra = divmod(n - fit - 1, per_line)
        count = full + 1
        moment = count * fit + per_line * count * full // 2
        result = (extra + 1) * w, (n, count, moment, i, i)
    if n <= 100 and not exact(result, layout(model, (i,) * n, state)):
        raise AssertionError("repetition oracle disagreement")
    return result


def flow_trace(n):
    # Reflow monospaced text at every possible left margin.
    for start in range(COLUMNS + 1):
        yield "query", 0, n, start
    for i in range(205):
        yield "repeat", i, 21
    yield "repeat", 0, 21
    yield "replace", ((7, 5), (n - 1, 3))
    yield "query", 0, n, 0
    yield "query", n, n, 19
    # With width five and two occupied columns, the orbit begins
    # 2, 7, 12, 17, 5, 10, 15, 5. Test both sides of the recurrence.
    for count in (0, 1, 3, 4, 6, 7, 8, 11, 9, 13, 22, 17, 31, 50, 54,
                  (1 << 62) + 3, MAX_COUNT, 8, 2, MAX_COUNT):
        yield "repeat", 7, count, 2
    yield "replace", ((7, 1), (8, 7), (7, 6))
    yield "repeat", 7, MAX_COUNT, 2
    yield "query", 0, n, 0
    yield "replace", ()
    rng = Random(1)
    for turn in range(10):
        i = rng.randrange(2, n - 18)
        state = rng.randrange(20)
        read = "query", i - 2, rng.randrange(i + 16, n + 1), state
        yield read
        yield "replace", ((i, rng.randint(1, 19)), (i + 1, rng.randint(1, 19)))
        yield read
        yield "repeat", i, rng.randrange(100), state
        yield "query", i, i + 13 + turn % 3, state
        if turn % 3 == 0:
            yield "clear",
            yield read
    yield "clear",
    yield "query", 0, n


# A missing override inherits the last explicit style in document order.
def style_scan(piece, offset, state):
    return 0, next((item for item in reversed(piece) if item.value is not None), None)


def style_join(a, b):
    return a if b is None else b


def style_expected(model, op, i, n, state=0):
    if op == "repeat":
        return 0, model[i] if n else None
    active = None
    for item in model[i:n]:
        if item is not None:
            active = item
    return 0, active


def style(i, version):
    return i, version, bool(i % 2)


def style_trace(n):
    whole = "query", 0, n
    yield whole
    # Hide edits behind the same winning object in two different blocks.
    front = (0, 15, 16, 31, 32, 47, 48, 63, 64, 79, 80, 81)
    back = (332, 347, 348, 363, 364, 379, 380, 395, 396, 397)
    for j, i in enumerate(front):
        edits = ((i, style(i, 1)),)
        if j < len(back):
            k = back[j]
            edits += ((k, style(k, 1)),)
        yield "replace", edits
        yield whole
    # Reveal every previously hidden override before accessing partial ranges.
    for i in reversed(front + (82, 165, 270) + back + (n - 1,)):
        yield "replace", ((i, None),)
        yield whole
    yield "replace", tuple((i, style(i, 2)) for i in range(0, 83, 16))
    yield whole
    yield "replace", ((80, None), (395, style(395, 3)))
    yield "query", 1, n - 1
    yield whole
    yield "repeat", 395, MAX_COUNT
    yield "replace", ((395, style(395, 4)), (395, None))
    yield "repeat", 395, MAX_COUNT
    yield "query", 0, 166
    yield whole
    yield "clear",
    # Fill the reply table, invalidate one entry, then cross the edit limit.
    for j in range(512):
        lo = j % 128
        yield "query", lo, lo + 1 + j // 128
    yield "replace", ((0, style(0, 5)),)
    yield "query", 0, 1
    yield "query", 1, 3
    yield "query", 1, 2
    yield "replace", tuple((i, style(i, 6)) for i in range(2, 34))
    yield "query", 1, 2
    yield "query", 1, 3
    yield "query", 0, 1
    yield "replace", ((0, None),)
    yield "query", 0, 1
    yield whole
    yield "clear",
    yield whole


def main(interval_path, candidate_path):
    base = load("original_interval", interval_path).Interval
    make = load("tested_candidate", candidate_path).make
    replay(base, make, "flow", (1,) * 897, 7, 20, flow_scan, flow_join,
           Box((0, 0, 0, None, None)), flow_expected, flow_trace(897))
    styles = tuple(style(i, 0) if i in (82, 165, 270, 398) else None
                   for i in range(399))
    replay(base, make, "styles", styles, 83, 1, style_scan, style_join,
           None, style_expected, style_trace(len(styles)))
    print("PASS on both traces. Other transition graphs and resource limits untested.")


if __name__ == "__main__":
    main(*sys.argv[1:])
