"""Pass the original trial.py path as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from competitor import competitor


def _patterns():
    raw = bytes(range(251)) * 80
    for width in (1, 2, 3, 7, 12, 16):
        for stations, ticks in product((1, 2, 7), (0, 1, 3, 9)):
            yield "streams", width, stations, raw[:width * stations * ticks]
        for height, cols in product((0, 1, 3, 9), (1, 2, 5)):
            atlas = raw[:width * height * cols * 4]
            for ids in ((), (0,), (2, 1, 2), tuple(reversed(range(cols * 4))),
                        (1, 0, 1, 2) * cols):
                yield "glyphs", width, height, cols, ids, atlas
        yield "rings", width, 0, ()
        for slots in (0, 1, 2, 4, 13):
            banks = (raw[:width * slots], raw[7:7 + width * slots])
            for pivot in range(slots + 1):
                yield "rings", width, pivot, banks
        for pitch in (width, width + 1, width * 2):
            size = 130 * pitch + width  # The last record has no trailing gap.
            frames = (raw[:size], raw[17:17 + size])
            inc = tuple(range(3, 130, 2))
            dec = tuple(reversed(inc))
            for ids in ((), (0,), (2, 1), (3,) * 80, (130, 2, 4, 0, 2),
                        inc, dec, tuple(range(7, 111, 3)),
                        inc[:7] + (0, 130) + inc[9:],
                        dec[:30] + (7, 9) + dec[32:],
                        tuple(i * 23 % 101 for i in range(101))):
                yield "mesh", width, pitch, ids, frames
        yield "mesh", width, width, (0, 1, 2), ()
    for ids in product(range(4), repeat=4):
        yield "mesh", 3, 6, ids, (raw[:24],)


def _same(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    assert all(type(part) is bytes for part in got)
    assert got == expected


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        for name, job in target.cases(seed).items():
            expected = target.direct(job)
            result = competitor(job)
            _same(result, expected)
            _same(target.strong(job), expected)
            _same(target.optimized(job), expected)
            saved.append((result, expected))
            if job[0] == "mesh":
                ids = job[3]
                deviations = sum(i != x for i, x in enumerate(ids))
                print(seed, name, len(ids), "positions,", deviations, "exceptions")
            else:
                print(seed, name, len(result), "parts,", sum(map(len, result)), "bytes")
    count = 0
    for job in _patterns():
        _same(competitor(job), target.direct(job))
        count += 1
    for got, expected in saved:
        _same(got, expected)
    print("Passed", len(saved), "seeded jobs and", count, "extra layouts.")


if __name__ == "__main__":
    main(sys.argv[1])
