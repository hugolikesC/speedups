"""Standalone checks on small synthetic inputs and a maximal-count example."""

from random import Random

from analysis import describe


def event_at(runs, i):
    for b, n in runs:
        if i < n:
            return b
        i -= n
    raise AssertionError("position outside stream")


def reference(sample):
    """Small counts only. Count transitions individually without storing words."""
    (table, _), requests = sample
    s, m = len(table), len(table[0])
    counts = [n for _, runs in requests for _, n in runs]
    assert max(counts, default=0) <= 8
    lengths = [sum(n for _, n in runs) for _, runs in requests]
    visits, entries = set(), set()
    volume = [0] * m
    switches = revisits = 0
    for state, runs in requests:
        last = None
        for b, n in runs:
            if n:
                entries.add((state, b, n))
            seen = set()
            for _ in range(n):
                switches += last is not None and b != last
                last = b
                volume[b] += 1
                visits.add((state, b))
                revisits += state in seen
                seen.add(state)
                state = table[state][b]

    edits = []
    repeated = starts = equal = shared = shorter = 0
    for i in range(1, len(requests)):
        a, x = requests[i - 1]
        b, y = requests[i]
        repeated += a == b and x == y
        starts += a != b
        edits.append(max(len(x), len(y)) - sum(p == q for p, q in zip(x, y)))
        limit = min(lengths[i - 1], lengths[i])
        shorter += limit
        prefix = 0
        while prefix < limit and event_at(x, prefix) == event_at(y, prefix):
            prefix += 1
        shared += prefix
        equal += lengths[i - 1] == prefix == lengths[i]

    return dict(
        states=s, symbols=m, table_cells=s * m, requests=len(requests),
        runs=len(counts), empty_requests=sum(r == () for _, r in requests),
        zero_step_requests=lengths.count(0), zero_runs=counts.count(0),
        unit_runs=counts.count(1), runs_over_states=sum(n > s for n in counts),
        max_count=max(counts, default=0), count_bits=sum(len(bin(n)) - 2 for n in counts if n),
        steps=sum(counts), max_request_steps=max(lengths, default=0),
        effective_runs=switches + sum(n > 0 for n in lengths), symbol_switches=switches,
        used_symbols=len(set(b for _, b in visits)), busiest_symbol_steps=max(volume),
        distinct_starts=len(set(a for a, _ in requests)),
        distinct_requests=sum(r not in requests[:i] for i, r in enumerate(requests)),
        distinct_positive_runs=len(set(p for _, r in requests for p in r if p[1])),
        distinct_run_inputs=len(entries), visited_cells=len(visits),
        within_run_revisits=revisits, adjacent_repeats=repeated, start_changes=starts,
        run_changes_0=edits.count(0), run_changes_1=edits.count(1),
        run_changes_2_3=sum(e in (2, 3) for e in edits),
        run_changes_4_plus=sum(e >= 4 for e in edits), equal_stream_pairs=equal,
        shared_prefix_steps=shared, shorter_stream_steps=shorter,
    )


def check(sample):
    saved = sample[1].copy()
    expected = reference(sample)
    answer = describe(sample)
    assert all(type(k) is str and type(v) is int for k, v in answer.items())
    assert answer == expected, (answer, expected)
    describe((sample[0], [])).clear()
    describe(sample).clear()
    assert answer == expected and sample[1] == saved


def main():
    spec = (((1, 0), (2, 1), (1, 2)), ((-10**9, 0), (0, 1), (10**9, -1)))
    check((spec, []))
    split = ((0, 2), (1, 0), (0, 3))
    check((spec, [(0, ()), (0, ((0, 0),)), (1, split), (1, split), (2, split),
                  (2, ((0, 5),)), (0, ((0, 5), (1, 1))), (0, ((0, 3), (1, 1))),
                  (0, ((0, 1),) * 6), (0, ())]))
    for seed in (1, 2):
        rng = Random(seed)
        for _ in range(40):
            s, m = rng.randint(1, 6), rng.randint(1, 4)
            table = tuple(tuple(rng.randrange(s) for _ in range(m)) for _ in range(s))
            costs = tuple((0,) * m for _ in range(s))
            requests = [(rng.randrange(s), tuple((rng.randrange(m), rng.randrange(9))
                         for _ in range(rng.randrange(8)))) for _ in range(12)]
            check(((table, costs), requests))

    n = 2**63 - 1
    huge = describe((spec, [(0, ((0, n), (1, 0), (0, n), (1, 1))),
                            (0, ((0, n), (0, n), (1, 1))), (2, ((1, 1),))]))
    assert huge["steps"] == 4 * n + 3 and huge["max_request_steps"] == 2 * n + 1
    assert huge["shared_prefix_steps"] == 2 * n + 1 and huge["equal_stream_pairs"] == 1
    assert huge["within_run_revisits"] == 4 * n - 10
    assert huge["visited_cells"] == 4 and huge["distinct_run_inputs"] == 3
    print("checks passed")


if __name__ == "__main__":
    main()
