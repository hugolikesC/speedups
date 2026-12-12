"""Check occupancy, generator independence and optionally time the methods in isolation."""
import argparse
from itertools import combinations, combinations_with_replacement
from random import Random
from statistics import median
from time import perf_counter_ns
from types import GeneratorType

if __package__:
    from . import fixtures as f
else:
    import fixtures as f


def _events(starts, ends):
    """Independent chronological sweep, combining tied changes before measuring."""
    changes = {}
    for t in starts:
        changes[t] = changes.get(t, 0) + 1
    for t in ends:
        changes[t] = changes.get(t, 0) - 1
    count = peak = 0
    for time in sorted(changes):
        count += changes[time]
        peak = max(peak, count)
        assert count >= 0
    assert count == 0
    return peak


def _check_run(gen, expected, limit):
    assert type(gen) is GeneratorType
    for yields in range(max(1, limit)):
        try:
            value = next(gen)
        except StopIteration as stop:
            assert type(stop.value) is int and stop.value == expected
            return yields
        assert value is None
    raise AssertionError("exceeded the block count bound")


def _limits(n, peak):
    return {"scan": (n + f._SCAN_BLOCK - 1) // f._SCAN_BLOCK,
            "seek": (n - peak + f._SEEK_BLOCK) // f._SEEK_BLOCK}


def _small(intervals):
    # Directly count paired sessions containing each possible peak start.
    want = max((sum(a <= t < b for a, b in intervals) for t, _ in intervals), default=0)
    s = tuple(sorted(a for a, _ in intervals))
    e = tuple(sorted(b for _, b in intervals))
    assert f._direct(s, e) == _events(s, e) == want
    limits = _limits(len(s), want)
    _check_run(f._scan(s, e), want, limits["scan"])
    _check_run(f._seek(s, e), want, limits["seek"])


def _exhaustive():
    choices = tuple(combinations((-1, 0, 1, 2), 2))
    count = 0
    for n in range(8):
        for pairs in combinations_with_replacement(choices, n):
            _small(pairs)
            count += 1
    assert count == 1716
    for n in (31, 32, 33, 255, 256, 257):
        _small([(0, 10)] * n)
        _small([(t, t + 1) for t in range(n)])
        _small([(t, 2 * n - t) for t in range(n)])
    # The first probe after a yield finds a larger peak beyond a long gap.
    _small([(t, t + 1) for t in range(32)] + [(2**60, 2**60 + 3)] * 257)
    # With a final cluster of k sessions, the first maximum can occur at
    # release index n-k. This family needs all n-k+1 probes.
    for n in (33, 34, 65, 66, 257):
        for k in (2, n // 2, n):
            starts = tuple(range(n))
            ends = tuple(range(1, n - k + 1)) + (n,) * k
            assert _events(starts, ends) == k
            count = _check_run(f._seek(starts, ends), k, _limits(n, k)["seek"])
            assert count == (n - k) // f._SEEK_BLOCK


def _close(gen):
    gen.close()
    gen.close()
    try:
        next(gen)
    except StopIteration:
        return
    raise AssertionError("closed generator resumed")


def _drive(factory):
    gen = factory()
    try:
        while True:
            next(gen)
    except StopIteration as stop:
        return stop.value


def _timings(direct, factories, want):
    methods = [("direct", direct), *factories.items()]
    samples = {label: [] for label, _ in methods}
    rng = Random(307)
    for _ in range(9):
        rng.shuffle(methods)
        for label, method in methods:
            plain = label == "direct"
            t0 = perf_counter_ns()
            got = method() if plain else _drive(method)
            elapsed = perf_counter_ns() - t0
            assert type(got) is int and got == want
            samples[label].append(elapsed / 1000)
    return "  ".join(f"{key} {median(values):.2f} us" for key, values in samples.items())


def check(seed, quick=False, bench=False):
    if not quick:
        _exhaustive()
    profiles = {"m-staggered": 1, "m-hourly": 120, "m-teams": 4}
    rows = list(f.cases(seed))
    assert [r[0] for r in rows] == list(profiles)
    for name, direct, factories in rows:
        assert type(factories) is dict and list(factories) == ["scan", "seek"]
        starts, ends = f._logs(seed, profiles[name])
        n = len(starts)
        assert n == len(ends) == 14_400
        assert starts == tuple(sorted(starts)) and ends == tuple(sorted(ends))
        # Sorting preserves lower and upper bounds on each order statistic.
        assert all(540 <= b - a <= 690 for a, b in zip(starts, ends))
        want = _events(starts, ends)
        result = direct()
        assert type(result) is int and result == want
        counts = []
        for label, factory in factories.items():
            limit = _limits(n, want)[label]
            count = _check_run(factory(), want, limit)
            counts.append(count)
            assert count > 0
            _close(factory())
            live, interrupted = factory(), factory()
            assert live is not interrupted and next(live) is None
            for _ in range(max(1, count // 2)):
                assert next(interrupted) is None
            _close(interrupted)
            assert _check_run(live, want, limit) == count - 1
            assert _check_run(factory(), want, limit) == count
        line = f"{name:<13} peak {want:3}  yields {counts[0]}/{counts[1]}"
        if bench:
            line += " " + _timings(direct, factories, want)
        print(line)
    print("Checks passed.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable checks.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--quick", action="store_true", help="skip small exhaustive cases")
    parser.add_argument("--bench", action="store_true", help="report isolated median timings")
    check(**vars(parser.parse_args()))
