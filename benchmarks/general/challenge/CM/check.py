"""Compare full values and recursive types against a reviewed trial module."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from competitor import competitor, _dots, _runs


def _equal(left, right):
    if type(left) is not type(right) or left != right:
        return False
    return type(left) is not tuple or all(_equal(a, b) for a, b in zip(left, right))


def check(path):
    spec = spec_from_file_location('reference_trial', path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    count = 0

    def compare(job, sample=False):
        nonlocal count
        ref = trial.direct(job)
        result = competitor(job)
        if not _equal(result, ref):
            raise AssertionError((job[:2], len(job[2]), result, ref))
        count += 1
        if sample:
            for other in (trial.strong, trial.optimized):
                assert _equal(other(job), ref)
            saved.append((job, result, ref))

    for seed in (1, 2):
        for job in trial.cases(seed).values():
            compare(job, True)
        rng = Random(seed)

        def stream(size, lo, width):
            return bytes(lo + int(width * rng.random()) for _ in range(size))

        for width in (1, 2, 3, 5, 7, 11, 16, 23, 31, 32, 33, 41):
            for kind, state, lo, choices in (('relay', (3, True), 0, 2),
                                             ('pack', 32, 1, 32),
                                             ('raster', 249, 0, 256)):
                block = stream(width, lo, choices)
                data = (stream(13, lo, choices) + block * 130 +
                        stream(1, lo, choices) + block * 31 + stream(37, lo, choices))
                assert b''.join(word * n for word, n in _runs(data)) == data
                compare((kind, state, data))
        compare(('raster', 255, stream(131081, 0, 256)))

    for level, active in product(range(6), (False, True)):
        for pulse in (b'', b'\0', b'\1', b'\1\0', b'\1'*6 + b'\0'*5):
            compare(('relay', (level, active), pulse * 516))
    for used in range(33):
        for kit in (b'', b'\x01', b'\x20', bytes((11, 7, 6, 4, 2))):
            compare(('pack', used, kit * 2057))
    for shade in range(256):
        compare(('raster', 255 - shade, bytes([shade]) * 793))
    for length in (0, 1, 31, 32, 95, 96, 97, 65534, 65535, 65536, 131071):
        data = b'\xff' * length
        assert _equal(_dots(255, data), trial.direct(('raster', 255, data))[2])
        compare(('raster', 255, data))
    for job, result, ref in reversed(saved):
        assert _equal(result, ref) and _equal(competitor(job), ref)
    print('ok', count, 'full replies')


if __name__ == '__main__':
    check(sys.argv[1])
