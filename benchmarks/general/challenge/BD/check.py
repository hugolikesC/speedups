"""Run with the reviewed trial.py path as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from competitor import competitor


def _verify(answer, count):
    assert type(answer) is tuple and len(answer) == count
    for row in answer:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is int and type(row[1]) is int


def _check(target, job, controls=False):
    expected = target.direct(job)
    actual = competitor(job)
    _verify(expected, 1 + len(job[2]))
    _verify(actual, len(expected))
    assert actual == expected, (job, expected, actual)
    if controls:
        for method in (target.strong, target.optimized):
            other = method(job)
            _verify(other, len(expected))
            assert other == expected
    return actual, expected


def _small():
    # Every single substitution and its inverse on all small simple lines.
    for n in range(5):
        for chars in product(b'a,"', repeat=n):
            line = bytes(chars)
            edits = []
            for i in range(n):
                for c in b'a,"':
                    edits.extend(((i, 1, bytes([c])), (i, 1, line[i:i + 1])))
            yield "config", line, tuple(edits)
    # Switch out of packed mode with both parity signs and keep editing.
    for line in (b'"a,,', b',"",'):
        for d, added in ((1, bytes([92])), (1, bytes([10])), (2, b""),
                         (1, b'"a,'), (0, b'","')):
            yield "config", line, ((1, d, added), (0, 1, b'"'), (1, 0, b","))
    # An edit with unchanged current effect can matter after a prefix change.
    yield "kits", b"..C", ((1, 1, b"P"), (0, 1, b"S"), (0, 1, b"F"), (1, 1, b"B"))
    yield "meter", b"?LHHH", ((1, 1, b"?"), (0, 1, b"H"), (0, 1, b"M"))
    yield "config", b'a,"b\n', ((0, 1, b","),
                                (0, 0, bytes([92])), (2, 2, b'""'))
    for kind in ("config", "meter", "kits"):
        all_bytes = bytes(range(256))
        yield kind, b"", ((0, 0, b""), (0, 0, all_bytes),
                          (256, 0, b"SHP"), (0, 259, b""), (0, 0, b'"'))
        yield kind, all_bytes, tuple((255 - i, 1, bytes([i])) for i in range(256))


def _random(seed):
    rng = Random(seed)
    for kind, alphabet in (("kits", b"SFPBXC."), ("meter", b"LMH?"),
                           ("config", b'a,"' + bytes([10, 92]))):
        for size in (0, 1, 15, 16, 17, 103):
            def draw(n):
                return bytes(rng.choice(alphabet) if rng.randrange(5) else rng.randrange(256)
                             for _ in range(n))
            initial = draw(size)
            edits = []
            for _ in range(96):
                p = rng.randrange(size + 1)
                d = rng.randrange(min(6, size - p) + 1)
                addition = draw(rng.randrange(7))
                edits.append((p, d, addition))
                size += len(addition) - d
            yield kind, initial, tuple(edits)


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    count = 0
    for seed in (1, 2):
        for job in target.cases(seed).values():
            saved.append(_check(target, job, True))
            count += 1
        for job in _random(seed):
            _check(target, job)
            count += 1
    for job in _small():
        _check(target, job)
        count += 1
    assert all(a == b for a, b in saved)
    print("ok", count, "jobs")


if __name__ == "__main__":
    main(sys.argv[1])
