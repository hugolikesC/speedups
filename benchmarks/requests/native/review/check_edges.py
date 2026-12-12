"""Additional local tests for packaged checked query engines."""
import gc
from functools import partial
from weakref import ref


def cross_word(offsets, q, read, ask):
    if q < 16:
        return sum(map(read, offsets[q]))
    if q == 16:
        return sum(map(ask, range(16)))
    if q == 17:
        return ask(q=16) + read(i=offsets[-1][-1] if offsets[-1] else 0)
    return ask(q=17) - ask(q=16)


def verify_mask(make):
    requests = (18, 17, 16, *range(16))
    batches = 0
    for size in [1, 2, 63, *range(64, 1025, 64), *range(65, 1026, 64), 2051]:
        expected = [0] * size
        offsets = tuple(tuple(range(i, size, 16)) for i in range(16))
        compute = partial(cross_word, offsets)
        e = make(compute=compute, count=19, initial=tuple(expected))
        for t, length in enumerate((19, 0, 0, 31, 32, 33, 0, 33, 32, 31, 257)):
            indices = ((t * 13) % size, 0, size - 1) if t % 3 != 2 else (0,)
            edits = {i: t - i for i in indices}
            for i, value in edits.items():
                expected[i] = value
            total = sum(expected)
            tail = expected[offsets[-1][-1] if offsets[-1] else 0]
            values = [sum(expected[i::16]) for i in range(16)] + [total, total + tail, tail]
            roots = (requests * 14)[:length]
            actual = e.apply(requests=roots, edits=edits)
            assert actual == tuple(values[q] for q in roots), (size, t)
            batches += 1
            if length == 32:
                e.clear()
    return batches


class Missing(Exception):
    pass


class Service:
    def __init__(self, make):
        self.e = make(tuple(range(256)), 259, self.query)

    def query(self, q, read, ask):
        if q <= 255:
            return read(q)
        if q == 256:
            return sum(value or 0 for value in map(ask, range(256)))
        if q == 257:
            answer = ask(256)
            if read(65) is None:
                raise Missing
            return answer
        return ask(q=257)


def service(make):
    m = Service(make)
    marks = ref(m)
    e = m.e
    cold = e.apply({}, tuple(range(259)))
    total = 255 * 128
    assert cold == (*range(256), total, total, total)
    # Heap-side request index buffer. Rejected edits must leave all values intact.
    try:
        e.apply({127: 1000}, tuple(range(260)))
    except IndexError:
        pass
    else:
        raise AssertionError("invalid tail accepted")
    assert e.apply({}, (127,)) == (127,)
    # A later compiler phase can need a previously absent scalar.
    edits = {33: 1000, 65: None, 254: -100}
    try:
        e.apply(edits, (*range(256), 258))
    except Missing as err:
        previous_error = err
    else:
        raise AssertionError("missing exception")
    assert e.apply({}, (33, 65, 254)) == (1000, None, -100)
    assert e.apply({65: 65}, (258,)) == (total - 33 + 1000 - 254 - 100,)
    assert cold[65] == 65 and cold[254] == 254
    del previous_error, m, e
    return marks


def verify_constants(make):
    e = make(initial=(), compute=lambda q, read, ask: ('\ud800', b'x', None)[q], count=3)
    assert e.apply({}, requests=(0, 1, 2) * 11) == ('\ud800', b'x', None) * 11
    e.clear()
    assert e.apply({}, (2, 2)) == (None, None)
    e = make((0, 1), 0, lambda q, read, ask: None)
    assert e.apply({1: 2}, ()) == ()


def exercise(make):
    verify_constants(make)
    print("word and request boundaries", verify_mask(make))
    markers = [service(make) for _ in range(8)]
    gc.collect()
    released = sum(m() is None for m in markers)
    assert released == len(markers)
    print("cyclic services released", released)
