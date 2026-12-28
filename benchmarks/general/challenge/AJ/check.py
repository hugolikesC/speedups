"""Check full answers against the supplied trial at the path in argv[1]."""

import importlib.util
from random import Random
import sys

from competitor import competitor


def compare(answer, expected):
    assert type(answer) is type(expected) is tuple
    assert tuple(map(type, answer)) == tuple(map(type, expected)) == (int, int, bytes)
    assert answer == expected


def extras():
    # Empty and exact boundaries, temporary false periods, shifted tail.
    for tag, initial in (('frames', 255), ('export', 1), ('screen', 254)):
        for src in (b'', b'\x00', b'\xff', b'\x00' * 521, b'\xff' * 513,
                    b'abcdefgh' * 70 + b'X' + b'abcdefgh' * 90,
                    b'x' * 31 + bytes(range(256)) * 5,
                    bytes(range(71)) * 37 + b'z'):
            yield tag, initial, src

    # An odd number of quotes flips the next word's substitution mask.
    for state in (0, 1):
        for word in (b'",,', b'a\t,"b","c,,', b'","', b',\t,'):
            for copies in (34, 35):
                yield 'export', state, word * copies
    for used in (0, 1, 254, 255):
        for word in (b'\x01', bytes((0, 255, 0)), bytes((200, 40, 39, 182))):
            yield 'frames', used, word * 1021
    for error in (0, 127, 254):
        for word in (bytes((3, 12)), bytes((0, 255, 255)), bytes((1, 3, 7))):
            yield 'screen', error, word * 521
        yield 'screen', error, b''.join(bytes([t]) * (16 + t) for t in range(256))
        yield 'screen', error, b'\x01' * 17001 + b'\xfe' * 310 + b'\x00\xff'
    for seed in (1, 2):
        rand = Random(seed).random
        for size in (1, 7, 13, 32, 65, 129, 255, 257):
            word = bytes(int(rand() * 256) for _ in range(size))
            data = word * (3 + 1024 // size) + word[:size // 2]
            for tag, limit in (('frames', 256), ('export', 2), ('screen', 255)):
                yield tag, int(rand() * limit), data


def main(path):
    spec = importlib.util.spec_from_file_location('trial_under_review', path)
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == ('first', 'second', 'third', 'adverse')
        for payload in jobs.values():
            expected = trial.direct(payload)
            compare(trial.strong(payload), expected)
            compare(trial.optimized(payload), expected)
            result = competitor(payload)
            compare(result, expected)
            saved.append((result, expected, payload))
    count = 0
    for payload in extras():
        compare(competitor(payload), trial.direct(payload))
        count += 1
    for result, expected, payload in reversed(saved):
        compare(result, expected)
        compare(competitor(payload), expected)
    print(len(saved), 'trial jobs and', count, 'additional jobs passed')


if __name__ == '__main__':
    main(sys.argv[1])
