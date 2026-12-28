"""Differential checks including seam creation and invalidated suffixes."""

from itertools import product
from random import Random

from trial import cases, direct, label, optimized, strong


def validate(value, depth=0):
    t = type(value)
    if t is tuple:
        if depth >= 12:
            raise AssertionError('nesting')
        for x in value:
            validate(x, depth + 1)
    elif t is int:
        if value.bit_length() > 256:
            raise AssertionError('integer size')
    elif t is str:
        if not value.isascii():
            raise AssertionError('encoding')
    elif t not in (bytes, bool, type(None)):
        raise AssertionError(t)


def oracle(payload):
    kind, key, data, edits = payload

    def first():
        if kind == 'marker':
            return data.find(key)
        if kind == 'vacancy':
            return next((i for i, x in enumerate(data) if x == key), -1)
        return next((i for i, (x, y) in enumerate(zip(data, data[1:]))
                     if abs(x - y) >= key), -1)

    answers = [first()]
    for lo, hi, block in edits:
        if not 0 <= lo <= hi <= len(data):
            raise AssertionError('invalid splice')
        data = data[:lo] + block + data[hi:]
        answers.append(first())
    return tuple(answers)


def verify(payload):
    expected = oracle(payload)
    for fn in (optimized, direct, strong):
        answer = fn(payload)
        if type(answer) is not tuple or any(type(i) is not int for i in answer) or answer != expected:
            raise AssertionError((fn.__name__, payload[0], len(payload[2]), expected, answer))
    return expected


def small():
    # All binary markers of widths 1..3, binary inputs through length 4
    # and replacements through length 2. Undo every splice immediately.
    def words(low, high):
        return [bytes(x) for n in range(low, high + 1) for x in product(b'ab', repeat=n)]

    keys, blocks = words(1, 3), words(0, 2)
    count = 0
    for s in words(0, 4):
        for lo in range(len(s) + 1):
            for hi in range(lo, len(s) + 1):
                for block in blocks:
                    edits = ((lo, hi, block), (lo, lo + len(block), s[lo:hi]))
                    for key in keys:
                        verify(('marker', key, s, edits))
                        count += 1
    return count


def suffixes():
    # A later edit can add a better backup or erase it. A partial removal
    # can expose a second hit inside the previously inserted block.
    for edits in (
        ((2, 2, b'XXabXXab'), (4, 6, b'')),
        ((2, 2, b'ab'), (7, 7, b'ab'), (2, 4, b'')),
        ((2, 2, b'ab'), (12, 14, b'xx'), (2, 4, b'')),
        ((3, 4, b'ab'), (0, 1, b''), (2, 4, b'X')),
        ((1, 1, b'ab'), (3, 3, b'ab'), (1, 5, b'')),
    ):
        verify(('marker', b'ab', b'0123456789ab', edits))


def stress(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def seq(n):
        if kind == 'marker':
            return bytes(97 + draw(3) for _ in range(n))
        return tuple(draw(15) - 7 for _ in range(n))

    count = 0
    for kind, key in (('marker', b'a'), ('marker', b'abab'), ('marker', b'a' * 19),
                      ('vacancy', -1), ('jump', 6), ('jump', 0)):
        for n in (0, 1, 15, 16, 17, 31, 32, 33, 127, 521):
            initial = seq(n)
            edits = []
            for i in range(80):
                lo = draw(n + 1)
                hi = lo + draw(min(20, n - lo) + 1)
                if i % 19 == 0:
                    lo, hi = 0, n
                k = hi - lo if i % 3 == 0 else draw(24)
                edits.append((lo, hi, seq(k)))
                n += k - (hi - lo)
            verify((kind, key, initial, tuple(edits)))
            count += 1
    return count


def main():
    names = label()
    if (type(names) is not tuple or len(names) != 4 or len(set(names)) != 4
            or any(type(s) is not str or not s.isascii() or not 0 < len(s) <= 80 for s in names)):
        raise AssertionError('labels')
    saved = []
    prior = {}
    for seed in (1, 2):
        jobs = cases(seed)
        if tuple(jobs) != ('first', 'second', 'third', 'adverse') or jobs != cases(seed):
            raise AssertionError('case construction')
        for name, payload in jobs.items():
            validate(payload)
            expected = verify(payload)
            validate(expected)
            if (payload == prior.get(name) or len(repr(payload)) >= 1 << 20
                    or len(repr(expected)) >= 1 << 20):
                raise AssertionError(name)
            saved.append((payload, expected, optimized(payload)))
        prior = jobs
    seam = ('marker', b'abc', b'aXbc...abc', ((1, 2, b''), (1, 1, b'X')))
    if verify(seam) != (7, 0, 7):
        raise AssertionError('seam')
    suffixes()
    short = small()
    mixed = stress(1) + stress(2)
    for payload, expected, old in reversed(saved):
        if old != expected or optimized(payload) != expected or strong(payload) != expected:
            raise AssertionError('replay')
    print('Passed 8 jobs, seam example,', short, 'splice/undo pairs and', mixed, 'mixed streams')


if __name__ == '__main__':
    main()
