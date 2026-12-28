"""Run with python3 -B check.py PATH_TO_TRIAL_PY."""

import importlib.util
import sys
from random import Random

from competitor import competitor


def oracle(payload):
    operation, rows = payload
    result = []
    for old, proposed, gate, info in rows:
        row = bytearray()
        for i, (a, b, enabled) in enumerate(zip(old, proposed, gate)):
            value = a
            if enabled and a != b:
                if operation == 'proof':
                    pair = bytes((a, b))
                    valid = pair.isalpha() and (pair.isupper() or pair.islower())
                elif operation == 'scan':
                    valid = (b - info[i]) ** 2 < (a - info[i]) ** 2
                else:
                    stock, pack = info
                    valid = b in range(0, stock[i] + 1, pack[i])
                if valid:
                    value = b
            row.append(value)
        result.append(bytes(row))
    return tuple(result)


def compare(module, job):
    correct = oracle(job)
    for method in (module.direct, module.strong, module.optimized, competitor):
        got = method(job)
        assert type(got) is tuple and all(type(row) is bytes for row in got)
        assert got == correct, (job[0], method.__name__)
    return got, correct


def boundaries(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    sizes = (0, 1, 2, 31, 32, 33, 64, 95, 96, 97, 127, 128, 129, 513)
    for kind in ('proof', 'order', 'scan'):
        yield kind, ()
        rows = []
        for n in sizes:
            old = bytes(pick(256) for _ in range(n))
            if kind == 'proof':
                info = None
            elif kind == 'scan':
                info = bytes(pick(256) for _ in range(n))
            else:
                info = (bytes(pick(256) for _ in range(n)),
                        bytes(1 + pick(255) for _ in range(n)))
            for changes in (0, 1, 11, 12, 13, n):
                new = bytearray(old)
                for i in range(min(changes, n)):
                    new[i] ^= 1 + pick(255)
                if n > 96:
                    new[-1] ^= 128
                for gate in (bytes(n), b'\1' * n, bytes(pick(2) for _ in range(n))):
                    rows.append((old, bytes(new), gate, info))
            rows.append((old, old, b'\1' * n, info))
        yield kind, tuple(rows)


def main(path):
    spec = importlib.util.spec_from_file_location('submitted', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    saved = []
    for seed in (1, 2):
        jobs = module.cases(seed)
        assert tuple(jobs) == ('first', 'second', 'third', 'adverse')
        for name, job in jobs.items():
            saved.append(compare(module, job))
            rows = [r for r in job[1] if r[0] != r[1]]
            changes = unlocked = live = dense = 0
            for old, new, gate, _ in rows:
                dense += len(old) <= 96 or sum(a != b for a, b in zip(old[:96], new[:96])) >= 12
                for a, b, g in zip(old, new, gate):
                    changes += a != b
                    unlocked += g
                    live += g and a != b
            print(seed, name, 'unequal/short-or-dense/bytes/changed/open/both',
                  len(rows), dense, sum(len(r[0]) for r in rows), changes, unlocked, live)
        assert jobs == module.cases(seed)
        for job in boundaries(seed):
            saved.append(compare(module, job))
    # Every ordered pair of byte values, including punctuation and non-ASCII.
    old = b''.join(bytes([x]) * 256 for x in range(256))
    new = bytes(range(256)) * 256
    saved.append(compare(module, ('proof', ((old, new, b'\1' * len(old), None),))))
    saved.append(compare(module, ('scan', ((b'\x00\x02\xff', b'\x02\x00\x00',
                                            b'\x01' * 3, b'\x01\x01\x00'),))))
    assert all(answer == correct for answer, correct in saved)
    print('All ordered, typed and retained outputs passed.')


if __name__ == '__main__':
    main(sys.argv[1])
