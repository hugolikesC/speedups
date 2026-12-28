"""Differential audit of ordered carton manifests over editable event streams."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(*args):
        raise AssertionError("operation on an opaque value")

    __setattr__ = __delattr__ = __bool__ = forbidden
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden


def _callbacks(capacity):
    # A positive station adds units. Zero seals a partial carton, if present.
    def scan(piece, offset, fill):
        assert type(piece) is tuple and piece
        manifest = []
        for station, item in enumerate(piece, offset):
            if item.value:
                full, fill = divmod(fill + item.value, capacity)
                if full:
                    manifest.append((station, capacity, full))
            elif fill:
                manifest.append((station, fill, 1))
                fill = 0
        return fill, Opaque(tuple(manifest))

    def join(left, right):
        a, b = left.value, right.value
        if a and b and a[-1][:2] == b[0][:2]:
            i, used, copies = a[-1]
            return Opaque(a[:-1] + ((i, used, copies + b[0][2]),) + b[1:])
        return Opaque(a + b)

    return scan, join, Opaque(())


def _oracle(values, capacity, op):
    name, start, end, fill = op
    if name == "repeat":
        # All cartons closed by repeated additions have the same origin.
        units = values[start]
        if not end:
            return fill, ()
        if not units:
            return 0, ((start, fill, 1),) if fill else ()
        count, remainder = divmod(fill + end * units, capacity)
        return remainder, ((start, capacity, count),) if count else ()

    manifest = []
    for station in range(start, end):
        units = values[station]
        if not units and fill:
            manifest.append((station, fill, 1))
            fill = 0
        closed = 0
        for _ in range(units):
            fill += 1
            if fill == capacity:
                closed += 1
                fill = 0
        if closed:
            manifest.append((station, capacity, closed))
    return fill, tuple(manifest)


def _verify(pair, expected, context):
    assert type(pair) is tuple and len(pair) == 2, context
    state, box = pair
    assert type(state) is int and type(box) is Opaque, context
    assert type(box.value) is tuple, context
    for line in box.value:
        assert type(line) is tuple and len(line) == 3, context
        assert all(type(v) is int for v in line), context
    assert (state, box.value) == expected, (context, expected, (state, box.value))


def _exercise(base, make, name, capacity, width, initial, ops):
    values = list(initial)
    objects = list(map(Opaque, initial))
    spec = (tuple(objects),) + _callbacks(capacity)
    reference = base(*spec, width=width, states=capacity)
    candidate = make(base, *spec, width=width, states=capacity)
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for number, op in enumerate(ops, 1):
        method = op[0]
        counts[method] += 1
        if method == "replace":
            edits = []
            for i, value in op[1]:
                if values[i] != value:
                    objects[i] = Opaque(value)
                    values[i] = value
                edits.append((i, objects[i]))
            args = (tuple(edits),)
        else:
            args = op[1:]
        expected = _oracle(values, capacity, op) if method in ("query", "repeat") else None
        for label, obj in (("base", reference), ("candidate", candidate)):
            context = name, capacity, label, number, op
            try:
                answer = getattr(obj, method)(*args)
            except Exception as error:
                raise AssertionError(context) from error
            if expected is None:
                assert answer is None, context
            else:
                _verify(answer, expected, context)
                if (method == "query" and op[1] == op[2]) or (method == "repeat" and not op[2]):
                    assert answer[1] is spec[-1], context
                saved.append((answer, expected, context))
    del reference, candidate, obj
    for answer, expected, context in saved:
        _verify(answer, expected, context)
    assert tuple(item.value for item in spec[0]) == initial
    return counts


def _ordinary(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    initial = tuple(0 if i % 13 == 12 else 1 + pick(14) for i in range(61))
    yield initial
    yield "query", 0, 61, 0
    for turn in range(30):
        index = 13 * pick(4) + 2 + pick(7)
        fill = pick(12)
        yield "query", index - 2, index + 9, fill
        yield "repeat", index, pick(35), fill
        yield "replace", ((index, 1 + pick(21)),)
        yield "query", 0, 61, fill
        if turn % 5 == 0:
            yield "replace", ((index, 0), (index + 1, pick(14)))
            yield "repeat", index, pick(50), fill
            yield "query", index, 61, fill
        if turn in (8, 21):
            yield ("clear",)


def _pressure(cap):
    # 13 blocks, the final one clipped. Change a prefix while retaining gaps
    # whose first incoming fill can change on every pass.
    yield tuple(1 + i % 5 for i in range(51))
    yield "query", 0, 51, 0
    yield "replace", ((0, 8), (3, 7), (4, 9), (14, 6), (37, 11), (50, 8))
    yield "query", 0, 51, 0
    yield "replace", ((0, 9), (3, 4), (4, 3))
    for q in range(cap):
        yield "query", 0, 51, q
    for i in range(20):
        q = i % cap
        yield "repeat", 3, 129, q
        yield "replace", ((3, 0), (0, i + 1), (3, i + 2), (3, i + 2))
        yield "repeat", 3, 129, q
        yield "query", 0, 51, q
        yield "query", 5, 37, q
        yield "query", i % 4, 50 - i % 6, q
    # Break the partition with an edit in a previously cached gap. Switch
    # between adjacent spans, then force a bulk invalidation.
    for index in (15, 16, 15, 14, 13, 13):
        yield "replace", ((index, 0), (index, index + 1))
        yield "query", 0, 51, 0
        yield "query", 4, 48, 0
    yield "replace", tuple((i, 1 + i % 7) for i in range(0, 51, 4))
    yield "replace", ((50, 0),)
    yield "query", 0, 51, cap - 1
    yield "query", 51, 51, cap - 1
    yield "replace", ()
    yield ("clear",)
    largest = (1 << 63) - 1
    for pos in range(12):
        yield "repeat", pos, largest, pos % cap
    yield "repeat", 11, largest, 0
    yield "replace", ((11, 0),)
    yield "repeat", 11, largest, cap - 1
    yield "replace", ((11, 13), (11, 1))
    for count in (0, 1, 2, 63, 64, 65, 1 << 62, largest):
        yield "repeat", 11, count, cap - 1
    yield ("clear",)
    yield "query", 0, 51, 0


def _load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(reference_path, candidate_path):
    if not __debug__:
        raise RuntimeError("Enable Python assertions for this audit")
    base = _load("reference", reference_path).Interval
    make = _load("candidate", candidate_path).make
    batches = []
    for seed in (1, 2):
        stream = _ordinary(seed)
        batches.append(_exercise(base, make, "ordinary-" + str(seed), 12, 6, next(stream), stream))
    for cap in (1, 16, 17):
        stream = _pressure(cap)
        batches.append(_exercise(base, make, "pressure", cap, 4, next(stream), stream))
    empty = (("query", 0, 0, 2), ("replace", ()), ("clear",))
    batches.append(_exercise(base, make, "empty", 3, 1, (), empty))
    totals = {op: sum(batch[op] for batch in batches) for op in batches[0]}
    print("PASS", sum(totals.values()), "operations per engine", totals)
    print("Limited to valid sequential calls and at most 17 states.")


if __name__ == "__main__":
    main(*argv[1:])
