"""Check the supplied monitor workload and an independent interval oracle."""

from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def window(p, name):
    """Find the true interval by binary searches on either side of a minimum."""
    n = p["n"]
    a, b, c = p[name + "_a"], p[name + "_b"], p[name + "_c"]

    def active(x):
        v = (a * x + b) * x + c
        return v <= 0 if name == "talk" else v < 0

    # For the rising linear test the minimum occurs at the left endpoint.
    mid = max(0, min(n - 1, -b // (2 * a))) if a else 0
    if not n or not active(mid):
        return 0, 0
    lo, hi = -1, mid
    while hi - lo > 1:
        x = (hi + lo) // 2
        if active(x):
            hi = x
        else:
            lo = x
    start = hi
    lo, hi = mid, n
    while hi - lo > 1:
        x = (hi + lo) // 2
        if active(x):
            lo = x
        else:
            hi = x
    return start, hi


def independent(p):
    fade = window(p, "rise")
    talk = window(p, "talk")
    mute = window(p, "mute")
    cuts = sorted({0, p["n"], *fade, *talk, *mute})

    def sample(x):
        if mute[0] <= x < mute[1]:
            return 0
        gain = p["rate"] * x if fade[0] <= x < fade[1] else p["peak"]
        if not talk[0] <= x < talk[1]:
            gain *= 2
        return gain * gain

    # On each piece the second difference is constant. Sample at most
    # three points without extending the polynomial past a breakpoint.
    result = 0
    for left, right in zip(cuts, cuts[1:]):
        length = right - left
        y0 = sample(left)
        result += length * y0
        if length > 1:
            y1 = sample(left + 1)
            result += comb(length, 2) * (y1 - y0)
        if length > 2:
            y2 = sample(left + 2)
            result += comb(length, 3) * (y2 - 2 * y1 + y0)
    return result


def verify(p, direct=None):
    saved = p.copy()
    answer = solve(p)
    assert type(answer) is int and answer == independent(p), (p, answer)
    if direct is not None:
        assert p["n"] <= 64
        assert answer == direct(p), (p, answer)
    assert p == saved
    # Scaling the slope and peak together scales the energy quadratically.
    changed = dict(p, rate=2, peak=-2 * p["rise_c"])
    assert solve(changed) * p["rate"] ** 2 == 4 * answer


def boundary_plan(rise, last, cut, duration):
    # At exactly 100 ticks the percentage endpoints are integer ticks.
    return {
        "n": 100, "rate": 18, "peak": 18 * rise,
        "rise_a": 0, "rise_b": 1, "rise_c": -rise,
        "talk_a": 1, "talk_b": -(20 + last), "talk_c": 20 * last,
        "mute_a": 1, "mute_b": -(cut - 1 + cut + duration),
        "mute_c": (cut - 1) * (cut + duration),
    }


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload.py path as the only argument")
    path = Path(sys.argv[1]).resolve()
    assert path.name == "workload.py"
    sys.path.insert(0, str(path.parent))
    import workload
    assert Path(workload.__file__).resolve() == path

    for seed in range(-130, 195):
        verify(workload.generate(seed, seed % 65), workload.direct)

    # Separate, adjacent, one tick in common, partial and complete overlap.
    for last, cut, duration in ((44, 80, 14), (49, 50, 10), (50, 50, 10),
                                (55, 50, 10), (59, 50, 10), (64, 50, 10)):
        for rise in (8, 19, 20, 21, 50, 51, 60):
            verify(boundary_plan(rise, last, cut, duration))
    for n in (65, 160, 429, 430, 2**27 - 1, 2**27, 2**49 + 1, 10**15 - 1, 10**15):
        for seed in (-37, 0, 3, 17, 74, 301, 962, 5409):
            verify(workload.generate(seed, n))


if __name__ == "__main__":
    main()
