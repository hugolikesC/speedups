"""Compare complete immutable answers, including overlapping and unused slots."""

from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from improved import improved


def load_module(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    op, rows, frames = payload

    def apply(x, y, z):
        if op == "price":
            def rounded(p):
                q, rem = divmod(p, 10000)
                return q + (rem >= 5000)
            amount = rounded(x * (10000 - y))
            return amount + rounded(amount * z)
        if op == "openings":
            common = x & y & z
            return sum(1 << k for k in range(47) if common >> k & 3 == 3)
        return "/" + "/".join((x, y, z)) + ".html"

    return tuple(tuple(apply(s[a], s[b], s[c]) for a, b, c in rows) for s in frames)


def validate(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for frame, want in zip(actual, expected):
        assert type(frame) is tuple and frame == want
        assert all(type(a) is type(b) for a, b in zip(frame, want))


def price_work(payload):
    """Count discount and tax stages from input incidences and net changes."""
    _, rows, frames = payload
    first = frames[0]
    n = len(first)
    x, y = rows[len(rows) // 2][2], rows[-1][2]
    assert n <= 6 * len(rows) and first != frames[1]
    assert x == y or first[x] == frames[1][x] or first[y] == frames[1][y]
    pairs = set((a, b) for a, b, _ in rows)
    assert len(pairs) == len(set(a for a, b in pairs))
    replay = taxes = len(rows)
    nets = len(pairs)

    def amount(state, a, b):
        return (state[a] * (10000 - state[b]) + 5000) // 10000

    for prev, cur in zip(frames, frames[1:]):
        edits = {i for i in range(n) if prev[i] != cur[i]}
        visits = sum(j in edits for row in rows for j in row)
        dense = 3 * len(edits) >= n or {n // 4, n // 2, 3 * n // 4} <= edits
        replay += len(rows) if dense else min(len(rows), visits)
        nets += sum(len({a, b} & edits) for a, b in pairs)
        taxes += sum((amount(prev, a, b) != amount(cur, a, b)) + (c in edits)
                     for a, b, c in rows)
    return replay, nets, taxes


def sparse_work(payload):
    """Count row evaluations on compact streams with sparse transitions."""
    op, rows, frames = payload
    n = len(frames[0])
    assert n <= 6 * len(rows)
    x, y = rows[len(rows) // 2][2], rows[-1][2]
    fused = (len(frames) > 2 and frames[0] != frames[1] and
             (x == y or any(frames[0][j] == frames[1][j] for j in (x, y))))
    degree = [0] * n
    for row in rows:
        for j in row:
            degree[j] += 1
    raw = effective = len(rows)
    for prev, cur in zip(frames, frames[1:]):
        changed = {j for j in range(n) if prev[j] != cur[j]}
        assert len(changed) * 3 < n
        assert not {n // 4, n // 2, 3 * n // 4} <= changed
        assert not {n // 4, n // 2, n - 1} <= changed
        raw += min(len(rows), sum(degree[j] for j in changed))
        if op == "openings":
            changed = {j for j in changed
                       if (prev[j] & (prev[j] >> 1)) != (cur[j] & (cur[j] >> 1))}
        effective += min(len(rows), sum(degree[j] for j in changed))
    return raw, effective, fused


def more_cases():
    for tag in ("price", "openings", "path"):
        yield "zero frames", (tag, ((0, 0, 0),), ())
        yield "zero rows", (tag, (), ((), (), ()))
        low, high = {
            "openings": (0, (1 << 48) - 1),
            "price": (0, 10000),
            "path": ("en", "category-2"),
        }[tag]
        start = (low,) * 9
        yield "one frame", (tag, ((0, 0, 0),), (start,))
        yield "identical", (tag, ((1, 2, 3),) * 3, (start,) * 9)
        rows = ((0, 1, 2), (0, 1, 2), (1, 1, 0), (2, 0, 1), (3, 2, 2))
        # Exhaust the 16 possible settings as both source and destination.
        states = tuple(combo + start[4:] for combo in product((low, high), repeat=4))
        sequence = [states[0], states[1]]
        for before, after in product(states, repeat=2):
            sequence.extend((before, after))
        yield "overlapping roles and ties", (tag, rows, tuple(sequence))

        # Force both successful and late-failing prefix proofs.
        base = (low, high, low)
        tail = tuple(base + ((low, high, low) if t % 2 else (high, low, high))
                     for t in range(8))
        rows = ((0, 1, 3), (1, 1, 4), (1, 2, 5))
        yield "bound left pair", (tag, rows, tail)
        yield "late prefix change", (tag, rows, tail + ((high,) + tail[0][1:],))
        yield "suddenly quiet", (tag, rows, tail[:2] + (tail[1],) * 10)

        wide = tuple((low,) * 256 + (high if t % 2 else low,) for t in range(8))
        yield "single used slot", (tag, ((256, 256, 256),), wide)
        yield "wide idle changes", (tag, ((150, 150, 7), (7, 7, 150)), wide)
        yield "wide active changes", (tag, ((256, 2, 256), (21, 2, 7)), wide)

    yield "half up at both stages", ("price", ((0, 1, 2), (0, 1, 3), (4, 1, 2)),
                                      tuple((p, d, 5000, 10000, 10**55 + p)
                                            for p, d in ((1, 5000), (3, 5000), (5, 5000),
                                                         (5, 10000), (0, 0), (1, 0))))
    yield "net unchanged", ("price", tuple((0, 1, c) for c in range(2, 10)),
                            tuple((p, 10000) + tuple(range(8)) for p in range(30)))
    conflict = ((0, 1, 2),) * 50 + ((0, 3, 2),)
    yield "late conflicting discount", ("price", conflict,
                                       tuple((t, 100, 333, 5000, 0) for t in range(16)))

    all_free = (1 << 48) - 1
    rows = tuple((0, 1, i) for i in range(2, 34))
    flicker = tuple((1 << t,) + (all_free,) * 33 for t in range(32))
    yield "isolated edits", ("openings", rows, flicker)
    yield "dense isolated edits", ("openings", rows,
                                    tuple((1 << t,) * 34 for t in range(20)))
    yield "highest adjacent bits", ("openings", rows,
                                    tuple((m,) + (all_free,) * 33
                                          for m in (0, 3 << 46, 1 << 47, all_free, 3)))
    # Rebuild every string even when only one value changes. Include a
    # dense transition after sparse changes and a subsequent sparse edit.
    yield "fresh equal objects", ("path", ((0, 1, 2), (1, 1, 3), (4, 0, 7)),
                                  tuple(tuple(f"section-{j}-{version if j == 3 else group}"
                                              for j in range(9))
                                        for version, group in ((0, 0), (1, 0), (1, 0),
                                                               (2, 1), (3, 1))))
    # Two varying probes can suggest dense changes even with mostly fixed rows.
    sparse = [(0, 1, 2 + (i % 16)) for i in range(128)]
    sparse[64], sparse[-1] = (0, 1, 18), (0, 1, 19)
    frames = tuple(("en", "books") + tuple(f"chapter-{i}" for i in range(16))
                   + (f"appendix-{j}", f"index-{j}") for j in range(12))
    yield "misleading dense probes", ("path", tuple(sparse), frames)
    # Changing the header and footer of every section passes the block
    # guard although every interior row is static.
    periodic = tuple((0, 1, 18 if i % 16 == 0 else 19 if i % 16 == 15 else 2 + i % 16)
                     for i in range(128))
    yield "periodic header and footer edits", ("path", periodic, frames)


def main(trial_path, competitor_path):
    trial = load_module("trial", trial_path)
    rival = load_module("rival", competitor_path)
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    saved = []
    failures = []
    tests = 0

    def run(name, payload):
        nonlocal tests
        tests += 1
        expect = reference(payload)
        for func in methods:
            argument = deepcopy(payload)
            try:
                reply = func(argument)
                validate(reply, expect)
                assert argument == payload
                saved.append((name, func.__name__, reply, expect))
            except Exception as exc:
                failures.append((name, func.__name__, repr(exc)))

    for seed in (1, 2):
        for label, payload in trial.cases(seed).items():
            run(f"seed {seed} {label}", payload)
            op, rows, frames = payload
            print("seed", seed, label, op, "rows", len(rows), "frames", len(frames))
            if op == "price":
                print("  occurrence evaluations, staged discounts, staged taxes",
                      price_work(payload))
            if op == "openings":
                print("  occurrence and projected evaluations, fused setup", sparse_work(payload))
            if op == "path":
                width = 1 + max(max(a, b) for a, b, _ in rows)
                x, y = rows[len(rows) // 2][2], rows[-1][2]
                dense = x != y and all(frames[0][j] != frames[1][j] for j in (x, y))
                gated = dense and len(frames) >= 6 and width < len(frames[0]) and all(
                    p[:width] == q[:width] and
                    all(p[c] != q[c] for _, _, c in rows[::16])
                    for p, q in zip(frames, frames[1:]))
                print("  prefix width", width, "bound", gated)
                if not gated:
                    print("  occurrence and sparse evaluations, fused setup", sparse_work(payload))
    for name, payload in more_cases():
        run(name, payload)
        if name == "periodic header and footer edits":
            _, rows, frames = payload
            assert all(p[:2] == q[:2] and all(p[c] != q[c] for _, _, c in rows[::16])
                       for p, q in zip(frames, frames[1:]))
            assert all(max(a, b) < 2 for a, b, _ in rows)
            print(name, "occurrence paths", sparse_work(payload)[0],
                  "bound paths", len(rows) * len(frames))
        if name == "net unchanged":
            print(name, "occurrence evaluations, staged discounts, staged taxes",
                  price_work(payload))
        if name == "isolated edits":
            print(name, "occurrence and projected evaluations, fused setup",
                  sparse_work(payload))
    for name, method, reply, expected in saved:
        try:
            validate(reply, expected)
        except AssertionError:
            failures.append((name, method, "changed saved reply"))
    print("jobs", tests, "methods", len(methods), "saved replies", len(saved))
    if failures:
        raise AssertionError(failures)
    print("All exact comparisons passed.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Pass the original trial module and the independent competitor module.")
    main(*sys.argv[1:])
