"""Compare the specialist with direct sums and a quadratic bisection oracle."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def by_intervals(p):
    """Split each predicate at its vertex, then find flips on either side."""
    n = p["n"]
    cuts = {0, n}

    def split(a, b, c, minimum):
        def active(x):
            return (a * x + b) * x + c >= minimum

        middle = min(n, max(0, (-b) // (2 * a) + 1))
        cuts.add(middle)
        for left, right in ((0, middle), (middle, n)):
            if right - left < 2 or active(left) == active(right - 1):
                continue
            first = active(left)
            while right - left > 1:
                mid = (left + right) // 2
                if active(mid) == first:
                    left = mid
                else:
                    right = mid
            cuts.add(right)

    split(p["sun_a"], p["sun_b"], p["dark_c"], 0)
    split(p["sun_a"], p["sun_b"], p["edge_c"], 1)
    split(p["quiet_a"], p["quiet_b"], p["quiet_c"], 1)
    boundaries = sorted(cuts)
    total = 0
    for x, end in zip(boundaries, boundaries[1:]):
        sun = p["sun_a"] * x * x + p["sun_b"] * x
        watts = p["cabinet"]
        if sun + p["dark_c"] >= 0:
            quiet = p["quiet_a"] * x * x + p["quiet_b"] * x + p["quiet_c"] > 0
            watts += p["street"] * (p["low_w"] if quiet else p["full_w"])
            watts += p["crossings"] * p["full_w"]
        elif sun + p["edge_c"] > 0:
            watts += (p["crossings"] + p["street"]) * p["edge_w"]
        total += (end - x) * watts
    return total


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Pass the path to workload.py")
    path = Path(sys.argv[1]).resolve(strict=True)
    assert path.name == "workload.py"
    sys.path.insert(0, str(path.parent))
    import workload
    assert Path(workload.__file__).resolve() == path

    def check(p):
        original = p.copy()
        got = solve(p)
        assert p == original and type(got) is int
        assert got == by_intervals(p), (p, got)
        if p["n"] <= 128:
            assert got == workload.direct(p), (p, got)
        # Changing only standby power cannot affect the lighting decisions.
        change = 1 if p["cabinet"] < 12 else -1
        other = dict(p, cabinet=p["cabinet"] + change)
        assert solve(other) == got + p["n"] * change

    for seed in (0, 7, 23, 319):
        for n in range(129):
            check(workload.generate(seed, n))
        for n in (10**9 + 7, 2**49, 10**15 - 1, 10**15):
            check(workload.generate(seed, n))

    # Force exact darkness ties at 3 and 7 slots, and twilight ties at
    # 5 slots and 4*k+2 slots with a 75 percent threshold.
    for n, dark, edge in ((3, 58, 74), (7, 68, 81), (5, 60, 81),
                          (6, 58, 75), (10**15 - 2, 68, 75)):
        p = workload.generate(11, n)
        first = n * 230 // 1440
        last = n - 1 - n * 105 // 1440
        p.update(dark_c=dark * n * n // 100 + 1 - 2 * n,
                 edge_c=(edge * n * n + 99) // 100 + 1 - 2 * n,
                 quiet_b=-(first + last), quiet_c=first * last)
        check(p)
    print("OK  516 tiny generated cases, 16 large generated cases, 5 forced ties")


if __name__ == "__main__":
    main()
