"""Check the full results against an independent eager evaluator."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
from sys import argv

from improved import _decide, improved


def load(name, path):
    """Use only the two previously reviewed source modules."""
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def value(kind, row):
    if kind == "page":
        used = lines = 0
        for width in row:
            if used and used + 1 + width <= 24:
                used += 1 + width
            else:
                lines += 1
                used = width
        return lines
    if kind == "dispatch":
        # Latest possible start compatible with the suffix.
        latest = None
        for release, duration, due in reversed(row):
            end = due if latest is None else min(due, latest)
            latest = end - duration
            if latest < release:
                return 0
        return int(latest is None or latest >= 0)
    if kind == "sensor":
        change = sum(abs(a - b) for a, b in zip(row, row[1:]))
        return int(change >= (len(row) - 1) * 80)
    raise ValueError(kind)


def oracle(payload):
    kind, initial, frames = payload
    rows = list(initial)
    replies = []
    for batch, threshold in frames:
        for index, row in batch:
            rows[index] = row
        replies.append(sum(value(kind, row) for row in rows) >= threshold)
    return tuple(replies)


def visible(original):
    for seed in (1, 2):
        for name, payload in original.cases(seed).items():
            yield f"seed {seed} {name}", payload


def examples():
    yes = ((0, 2, 2),)
    no = ((0, 2, 1),)
    yield "prefix", ("dispatch", (yes,) * 512,
                     (((), 1),) + tuple((((i, no),), 1) for i in range(3)))
    yield "one volatile witness", ("dispatch", (yes,) + (no,) * 64,
                                    (((), 1), (((0, yes),), 1)))
    yield "one hot key", ("dispatch", (yes,) * 80,
                          (((), 80),) + ((((0, yes),) * 80, 80),) * 40)
    for label, rows in (("early failures", (no,) * 20),
                        ("misleading prefix", (yes,) * 2 + (no,) * 7 + (yes,) * 11)):
        yield label, ("dispatch", (yes,) * 20, ((tuple(enumerate(rows)), 9),))
    writes = tuple((i, no if i % 3 else yes) for i in range(128))
    shadowed = tuple((writes, 0 if i % 2 else 129) for i in range(24))
    yield "overwritten batches", ("dispatch", (yes,) * 128,
                                  shadowed + ((tuple((i, yes) for i in range(128)), 64),))
    yield "repeated key cannot shadow", ("dispatch", (yes,) * 20, (
        ((), 20), (((1, no),), -1), (((0, yes),) * 20, 20), ((), 19)))
    yield "long traces", ("sensor", (bytes(range(256)) * 4, b"\x00\xff" * 512),
                          (((), 1), (((1, bytes([80]) * 4096),), 1), ((), 0)))


def edges():
    pools = {
        "page": ((24,), (24,) * 8, (12, 11), (12, 12), (1,) * 8, (24, 1, 22, 2)),
        "dispatch": (((0, 1, 0),), ((0, 1, 1),), (), ((3, 5, 8), (6, 4, 11)),
                     ((3, 5, 8), (6, 4, 12)), ((-4, 3, 3), (10**20, 4, 10**20 + 4))),
        "sensor": (bytes([0, 79]), bytes([0, 80]), bytes([0, 81]),
                   bytes([255, 175, 95]), bytes([0, 0, 159]), bytes([0, 0, 160])),
    }
    for kind, pool in pools.items():
        low, high = pool[:2]
        floor, span = (1, 7) if kind == "page" else (0, 1)
        yield kind + " no frames", (kind, pool, ())
        yield kind + " empty", (kind, (), (((), 0), ((), 1), ((), -1)))
        yield kind + " equality", (kind, pool, tuple(((), t) for t in range(50)))
        batches = ((), ((0, low),), ((1, high),), ((1, low), (1, high)),
                   ((1, low), (0, high)))
        targets = (2 * floor, 2 * floor + 1, 2 * (floor + span), 2 * (floor + span) + 1)
        choices = tuple(product(batches, targets))
        for initial in product((low, high), repeat=2):
            for frames in product(choices, repeat=2):
                yield kind + " two slots", (kind, initial, frames)

        # Move repeatedly between the prefix, pending and fully resolved states.
        for seed in (1, 2):
            rng = Random(seed)
            for n in (1, 9, 31):
                initial = tuple(rng.choice(pool) for _ in range(n))
                frames = []
                for _ in range(120):
                    size = rng.choice((0, 1, 2, n // 3, n, 2 * n))
                    edits = tuple((rng.randrange(n), rng.choice(pool)) for _ in range(size))
                    target = rng.randrange(floor * n - 1, (floor + span) * n + 3)
                    frames.append((edits, target))
                yield f"{kind} mixture {seed} {n}", (kind, initial, tuple(frames))


def control_counts(payload, expected):
    """Model the controls' evaluation orders independently of their caches."""
    kind, initial, frames = payload
    rows = list(initial)
    n = len(rows)
    base, cap = (1, 8) if kind == "page" else (0, 1)
    pending = dict(enumerate(initial))
    reset = True
    direct = queued = rival = 0
    for (edits, target), decision in zip(frames, expected):
        if reset or len(edits) >= n:
            queue = list(range(n))
        reset = len(edits) >= n
        for i, row in edits:
            rows[i] = row
            if i not in queue:
                queue.append(i)
        scores = [value(kind, row) for row in rows]
        for order in (list(range(n)), queue):
            settled = sum(scores) - sum(scores[i] for i in order)
            probes = 0
            while settled < target <= settled + len(order) * cap:
                settled += scores[order.pop(0)]
                probes += 1
            assert (settled >= target) == decision
            if order is queue:
                queued += probes
            else:
                direct += probes

        pending.update(edits)
        lower = sum(scores) - sum(scores[i] - base for i in pending)
        if lower < target <= lower + (cap - base) * len(pending):
            if cap == 1 and len(pending) == n and len(edits) >= n:
                side = 2 * target <= n
                need = target if side else n - target + 1
                for i in pending:
                    rival += 1
                    need -= scores[i] == side
                    if need == 0:
                        break
                assert (side == (need == 0)) == decision
            else:
                rival += len(pending)
                pending.clear()
        else:
            assert (lower >= target) == decision
    return direct, queued, rival


def score_count(payload, expected):
    kind, initial, frames = payload
    minimum, span = (1, 7) if kind == "page" else (0, 1)
    calls = 0

    def counted(row):
        nonlocal calls
        calls += 1
        return value(kind, row) - minimum

    replay = _decide(initial, frames, counted, minimum, span)
    assert replay == expected
    eager = len(initial) + sum(len(batch) for batch, _ in frames)
    return calls, eager


def main(original_path, rival_path):
    original = load("original", original_path)
    rival = load("rival", rival_path)
    methods = (original.direct, original.strong, original.optimized, rival.competitor, improved)
    failures = 0
    for group, jobs in (("visible", visible(original)), ("examples", examples()), ("edges", edges())):
        runs = decisions = 0
        for name, payload in jobs:
            runs += 1
            expected = oracle(payload)
            decisions += len(expected)
            for method in methods:
                try:
                    actual = method(payload)
                    if (type(actual) is not tuple or any(type(x) is not bool for x in actual)
                            or actual != expected):
                        raise AssertionError((expected, actual))
                except Exception as err:
                    failures += 1
                    print("FAIL", group, runs, name, method.__name__, repr(err))
            if group != "edges":
                called, eager = score_count(payload, expected)
                direct, queued, competitor = control_counts(payload, expected)
                print(name, "direct/eager/queue/rival/new", direct, eager, queued, competitor, called)
        print(group, runs, "jobs and", decisions, "decisions per method")
    print(len(methods), "methods,", failures, "failures")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    if len(argv) != 3:
        raise SystemExit("Expected the original and rival source files as two arguments.")
    main(argv[1], argv[2])
