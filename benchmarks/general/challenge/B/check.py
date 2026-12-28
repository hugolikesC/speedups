"""Compare the independent implementation with a supplied, reviewed trial.py."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate, product
from pathlib import Path
from random import Random
import sys

from competitor import competitor


def reference(kind, data, windows):
    answers = []
    for lo, hi in windows:
        piece = data[lo:hi]
        if kind == "queue":
            total = free = 0
            for release, length in piece:
                total += length
                free = max(free, release) + length
            item = total, free
        elif kind == "lines":
            widths = tuple(map(len, piece.split("\n")))
            item = len(widths)-1, widths[0], widths[-1], max(widths)
        elif not piece:
            item = None
        else:
            drop = max(peak - v for peak, v in zip(accumulate(piece, max), piece))
            item = min(piece), max(piece), drop
        answers.append(item)
    return tuple(answers)


def exact(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    for i, (x, y) in enumerate(zip(got, expected)):
        if y is None:
            assert x is None
        else:
            assert type(x) is tuple and all(type(v) is int for v in x)
            assert x == y, (i, x, y)


def all_ranges(size):
    spans = [(a, b) for a in range(size + 1) for b in range(a, size + 1)]
    return tuple(spans[1::2] + spans[::2][::-1] + spans[:3])


def synthetic():
    for length in range(6):
        windows = all_ranges(length)
        for data in product((-3, 0, 5), repeat=length):
            yield "pressure", data, windows
        for parts in product(("\n", "\r", "z"), repeat=length):
            yield "lines", "".join(parts), windows
    for data in product(((0, 0), (0, 7), (5, 1), (19, 2)), repeat=4):
        yield "queue", data, all_ranges(len(data))
    for kind, data in (("pressure", ()), ("queue", ()), ("lines", "")):
        yield kind, data, ()
        yield kind, data, ((0, 0),) * 3

    for seed in (1, 2):
        rng = Random(seed)
        for size in (1, 9, 113, 257):
            windows = [(0, size), (size, size), (0, size)]
            for _ in range(96):
                a = rng.randrange(size + 1)
                windows.append((a, rng.randrange(a, size + 1)))
            rng.shuffle(windows)
            yield "pressure", tuple(rng.randrange(-500, 500) for _ in range(size)), tuple(windows)
            rows = tuple((rng.randrange(400), rng.randrange(11)) for _ in range(size))
            yield "queue", rows, tuple(windows)
        for text in ("\n" * 701, " " * 801, "z" * 513 + "\nA\x00\n" * 173,
                     "\n".join("x" * rng.randrange(580) for _ in range(60)),
                     ("a" * 255 + "\n" + "B\n" * 53) * 9):
            size = len(text)
            wide = [(0, size), (0, size), (3, size - 8), (size, size)]
            wide += [(rng.randrange(size // 2), rng.randrange(size // 2, size + 1))
                     for _ in range(64)]
            yield "lines", text, tuple(wide)
            yield "lines", text, ((0, size),)
    huge = 1 << 127
    yield "pressure", (-huge, huge, -huge, 0, 1), all_ranges(5)
    yield "queue", ((huge, huge), (0, 0), (1, huge)), all_ranges(3)
    # All interiors miss the longest line. Force multiple levels of block maxima.
    for width in (200, 300):
        text = "W" * width + "\n" + "".join(("a" * (i % 13) + "\n") for i in range(4096))
        yield "lines", text, tuple((width + 1 + 17*i, len(text) - 31*i) for i in range(24))


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Pass the reviewed trial.py as the only argument")
    spec = spec_from_file_location("reviewed_trial", Path(sys.argv[1]))
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    for seed in (1, 2):
        samples = trial.cases(seed)
        assert tuple(samples) == ("first", "second", "third", "adverse")
        for name, payload in samples.items():
            before = repr(payload)
            expected = reference(*payload)
            for method in (trial.direct, trial.strong, trial.optimized, competitor):
                result = method(payload)
                exact(result, expected)
                saved.append((result, expected))
            assert before == repr(payload)
            print(seed, name, len(expected), "answers passed")
    jobs = answers = 0
    for payload in synthetic():
        result = reference(*payload)
        exact(competitor(payload), result)
        exact(trial.optimized(payload), result)
        jobs += 1
        answers += len(result)
    for got, expected in saved:
        exact(got, expected)
    print(jobs, "additional jobs and", answers, "additional range answers passed")


if __name__ == "__main__":
    main()
