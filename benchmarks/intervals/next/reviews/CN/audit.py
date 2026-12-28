"""Run with a reviewed interval.py and candidate.py, in that order."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv


class Opaque:
    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, 'value', value)

    def forbidden(self, *args):
        raise TypeError('unexpected operation on an opaque value')

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __setattr__ = __delattr__ = __bool__ = __repr__ = __iter__ = __getitem__ = forbidden


def verify(reply, expected, context):
    if expected is None:
        if reply is not None:
            raise AssertionError((context, 'mutator must return None'))
        return
    if (type(reply) is not tuple or len(reply) != 2 or type(reply[0]) is not int
            or type(reply[1]) is not Opaque):
        raise AssertionError((context, 'incorrect result type'))
    value = reply[1].value
    if type(value) is not type(expected[1]) or (
            type(value) is tuple and any(type(v) is not int for v in value)):
        raise AssertionError((context, 'incorrect contribution type'))
    if (reply[0], value) != expected:
        raise AssertionError((context, 'expected', expected, 'received', (reply[0], value)))


class Audit:
    def __init__(self, name, base, make, data, scan, join, identity, states, width):
        args = tuple(map(Opaque, data)), scan, join, Opaque(identity)
        self.views = (base(*args, width=width, states=states),
                      make(base, *args, width=width, states=states))
        self.name = name
        self.saved = []
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)

    def call(self, operation, *args, expected=None):
        self.counts[operation] += 1
        for label, view in zip(('base', 'candidate'), self.views):
            context = self.name, label, operation, self.counts[operation]
            try:
                reply = getattr(view, operation)(*args)
            except Exception as error:
                raise AssertionError((context, 'unexpected exception')) from error
            verify(reply, expected, context)
            if expected is not None:
                self.saved.append((reply, expected, context))

    def edit(self, model, edits):
        self.call('replace', tuple((i, Opaque(v)) for i, v in edits))
        for i, value in edits:
            model[i] = value

    def finish(self):
        del self.views
        for reply, expected, context in self.saved:
            verify(reply, expected, ('saved', context))
        print(self.name, 'per engine', self.counts, 'saved replies', len(self.saved))


def valid_piece(piece, offset, state):
    if type(piece) is not tuple or not piece or type(offset) is not int or type(state) is not int:
        raise AssertionError('invalid scan arguments')


# An editable print strip. Its summary gives length, ink load and the
# first moment of that load measured from the start of the requested strip.
def ink_scan(piece, offset, phase):
    valid_piece(piece, offset, phase)
    load = moment = 0
    for j, tile in enumerate(piece):
        density, advance = tile.value
        amount = density * (phase + 1) + int((offset + j) % 11 == 0)
        load += amount
        moment += j * amount
        phase = (phase + advance) % 7 if advance else 0
    return phase, Opaque((len(piece), load, moment))


def ink_join(left, right):
    n, x, u = left.value
    m, y, v = right.value
    return Opaque((n + m, x + y, u + v + n * y))


def literal(data, positions, phase):
    loads = []
    for i in positions:
        ink, step = data[i]
        loads.append((1 + phase) * ink + (1 if i % 11 == 0 else 0))
        phase = 0 if not step else (phase + step) % 7
    return phase, (len(loads), sum(loads), sum(j * w for j, w in enumerate(loads)))


def repeated(data, index, n, phase):
    if n < 100:
        return literal(data, [index] * n, phase)
    density, step = data[index]
    mark = int(index % 11 == 0)
    if step == 0:
        unit = density + mark
        return 0, (n, n * unit + phase * density, n * (n - 1) // 2 * unit)
    # Each residue class contributes an arithmetic progression of positions.
    load = moment = 0
    for j in range(7):
        copies = (n + 6 - j) // 7
        unit = density * (1 + (phase + j * step) % 7) + mark
        load += copies * unit
        moment += unit * (copies * j + 7 * copies * (copies - 1) // 2)
    return (phase + n * step) % 7, (n, load, moment)


def ordinary(base, make):
    data = [(1 + i * 17 % 31, 1 + i % 6) for i in range(203)]
    data[92] = (15, 0)
    data[121] = data[122] = (4, 3)
    test = Audit('print strip', base, make, data, ink_scan, ink_join, (0, 0, 0), 7, 37)

    def query(a, b, phase):
        test.call('query', a, b, phase, expected=literal(data, range(a, b), phase))

    def repeat(i, count, phase):
        test.call('repeat', i, count, phase, expected=repeated(data, i, count, phase))

    for s in (0, 6, 2, 5):
        for a in (61, 91, 93, 109, 127):
            for b in (175, 188, 203):
                query(a, b, s)
        for i in (92, 121, 122):
            for count in (0, 1, 7, 31, 32, 33, 2**56 + 5, 2**63 - 1):
                repeat(i, count, s)
    query(203, 203, 6)
    query(0, 203, 3)
    for edit in ((), ((121, (8, 2)), (121, (9, 0)), (92, (4, 5))),
                 ((127, (7, 0)), (128, (6, 1)), (202, (10, 2)))):
        test.edit(data, edit)
        for i in (92, 121, 122):
            repeat(i, 2**63 - 1, 5)
        query(91, 203, 5)
        query(93, 203, 5)
    test.call('clear')
    query(91, 203, 5)
    repeat(121, 2**54 + 1, 6)
    test.finish()


# A proof output keeps every original address and color in exact order.
def proof_scan(piece, offset, state):
    valid_piece(piece, offset, state)
    return state, Opaque(b''.join(((i << 8) | x.value).to_bytes(3, 'big')
                                 for i, x in enumerate(piece, offset)))


def proof_join(a, b):
    return Opaque(a.value + b.value)


def adversarial(base, make):
    data = [(i * 37 + 5) % 256 for i in range(527)]
    test = Audit('address proof', base, make, data, proof_scan, proof_join, b'', 1, 23)

    def raw():
        return bytes(v for i, color in enumerate(data) for v in (i // 256, i % 256, color))

    trace = raw()

    def query(a, b):
        test.call('query', a, b, expected=(0, trace[3*a:3*b]))

    def repeat(i, count):
        test.call('repeat', i, count, expected=(0, trace[3*i:3*i+3] * count))

    query(0, 527)
    query(0, 512)
    # All intervals cross 256. Every endpoint on either side occurs.
    for shift in (0, 47, 87, 121):
        for a in range(256):
            query(a, 257 + (a + shift) % 256)
    query(0, 512)
    for mid in (128, 384, 128, 384):
        for delta in (0, 1, 15, 16, 17):
            query(mid - 48 + delta, mid + 65 - delta)
    for length in (0, 1, 12, 13, 47, 48, 49):
        query(527 - length, 527)
    for i in range(129):
        repeat(i, 1 + i % 13)
    repeat(0, 19)
    repeat(256, 19)

    for edits in (((256, 2), (256, 1)), ((22, 9), (23, 11), (526, 12)),
                  tuple((23 * i, 77) for i in range(11)),
                  tuple((23 * i, 55) for i in range(12))):
        test.edit(data, edits)
        trace = raw()
        query(192, 527)
        query(193, 526)
        query(0, 527)
        repeat(256, 19)
    # Rebuild a tree, then accumulate dirty leaves across two edits.
    test.edit(data, ((300, 120),))
    trace = raw()
    query(0, 527)
    for edits in (((255, 19), (256, 41)), ((256, 5), (25, 111))):
        test.edit(data, edits)
        trace = raw()
        query(128, 384)
    query(0, 527)
    test.call('clear')
    query(0, 527)
    repeat(0, 19)
    test.finish()


def load(path, name):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == '__main__':
    interval = load(argv[1], 'interval')
    candidate = load(argv[2], 'candidate')
    ordinary(interval.Interval, candidate.make)
    adversarial(interval.Interval, candidate.make)
    print('All tested replies matched. Other callbacks and operation orders remain untested.')
