"""Pass the reference trial.py path as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate
from random import Random
import sys

from competitor import competitor


def _verify(target, payload):
    _, _, cuts, widths = payload
    expected = target.direct(payload)
    outputs = (competitor(payload), target.strong(payload), target.optimized(payload))
    for answer in (expected,) + outputs:
        assert type(answer) is tuple and len(answer) == len(widths)
        for row, width in zip(answer, widths):
            assert type(row) is tuple and len(row) == len(cuts) - width
            assert all(type(x) is int for x in row)
        assert answer == expected
    return outputs[0], expected


def _extra(seed):
    rng = Random(seed)
    for n in (1, 2, 3, 4, 5, 8, 9, 16, 33, 64):
        middle = n // 2 + 1
        for sizes in ((0,) * n, (1,) * n, tuple(rng.randrange(7) for _ in range(n)),
                      (0,) * (n // 2) + (41,) + (0,) * (n - 1 - n // 2)):
            cuts = tuple(accumulate(sizes, initial=0))
            size = cuts[-1]
            text = "".join(rng.choice("ab\n\r") for _ in range(size))
            signed = tuple(rng.randrange(-20, 21) * (1 << 90) for _ in range(size))
            levels = tuple(rng.randrange(5) for _ in range(size))
            for widths in ((n,), (1,), (n, middle, n, middle), (n, 1, middle, 1),
                           tuple(range(n, middle - 1, -1))):
                yield "lines", text, cuts, widths
                yield "stock", signed, cuts, widths
                yield "peak", levels, cuts, widths
    # Opposing peak frontiers, plateaus, ties and end-dominated windows.
    cuts = tuple(range(48))
    widths = (46, 24, 37, 28, 26, 24, 47)
    for pos in range(47):
        levels = tuple(90 if i == pos else abs(i - 23) for i in range(47))
        yield "peak", levels, cuts, widths
    for levels in (tuple(range(47)), tuple(reversed(range(47))), (0,) * 47,
                   tuple(abs(i - 23) for i in range(47))):
        yield "peak", levels, cuts, widths


def main(path):
    spec = spec_from_file_location("reference_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        for payload in target.cases(seed).values():
            saved.append(_verify(target, payload))
        for payload in _extra(seed):
            _verify(target, payload)
    assert all(actual == expected for actual, expected in saved)
    print("Full ordered values and exact types passed for both suites and extra cases.")


if __name__ == "__main__":
    main(sys.argv[1])
