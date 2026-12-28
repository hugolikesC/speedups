"""Standalone, bounded differential checks for analysis.describe."""

from random import Random

from analysis import describe


def reference(values, requests):
    """Use slices, explicit index sets and pair lists on small inputs."""
    def winner(q):
        left, right = q
        if left < right:
            part = values[left:right]
            return left + part.index(min(part))
        return None

    def indices(q):
        return set(range(*q))

    def movement(pair):
        return sum(abs(x - y) for x, y in zip(*pair))

    flat = [q for row in requests for q in row]
    lengths = [r - l for l, r in flat]
    parts = [values[l:r] for l, r in flat if l != r]
    covers = [set().union(*map(indices, row)) for row in requests]
    transitions = list(zip(requests, requests[1:]))
    slots = [pair for a, b in transitions for pair in zip(a, b)]
    changes = [sum(x != y for x, y in zip(*pair)) for pair in slots]
    edits = [(winner(a), winner(b)) for a, b in slots
             if a != b and indices(a) and indices(b)]
    adjacent = list(zip(flat, flat[1:]))
    repeats = [q for i, q in enumerate(flat) if q in flat[max(0, i - 8192):i]]
    return dict(
        items=len(values),
        equal_neighbors=sum(a == b for a, b in zip(values, values[1:])),
        descents=sum(a > b for a, b in zip(values, values[1:])),
        requests=len(requests), empty_requests=requests.count(()),
        max_request_size=max(map(len, requests), default=0),
        intervals=len(flat), total_length=sum(lengths),
        max_length=max(lengths, default=0),
        empty_intervals=lengths.count(0), singletons=lengths.count(1),
        length_2_8=sum(2 <= x <= 8 for x in lengths),
        length_9_64=sum(9 <= x <= 64 for x in lengths),
        length_65_512=sum(65 <= x <= 512 for x in lengths),
        length_513_plus=sum(x >= 513 for x in lengths),
        full_intervals=flat.count((0, len(values))),
        tied_minima=sum(part.count(min(part)) > 1 for part in parts),
        distinct_min_indices=len(set(map(winner, flat)) - {None}),
        covered_items=len(set().union(*covers)),
        request_coverage=sum(map(len, covers)),
        retained_coverage=sum(len(a & b) for a, b in zip(covers, covers[1:])),
        within_request_repeats=sum(len(row) - len(set(row)) for row in requests),
        repeats_8192=len(repeats), repeat_length_8192=sum(r - l for l, r in repeats),
        repeated_requests=sum(a == b for a, b in transitions),
        retained_intervals=sum(min(a.count(q), b.count(q))
                               for a, b in transitions for q in set(a)),
        slots_added=sum(len(b[len(a):]) for a, b in transitions),
        slots_removed=sum(len(a[len(b):]) for a, b in transitions),
        slots_unchanged=changes.count(0),
        slots_one_endpoint_changed=changes.count(1),
        slots_both_endpoints_changed=changes.count(2),
        endpoint_movement=sum(map(movement, slots)),
        slot_overlap_length=sum(len(indices(a) & indices(b)) for a, b in slots),
        adjacent_endpoint_movement=sum(map(movement, adjacent)),
        adjacent_overlap_length=sum(len(indices(a) & indices(b)) for a, b in adjacent),
        edited_nonempty_pairs=len(edits),
        edits_preserving_min_index=sum(a == b for a, b in edits),
    )


def check(values, requests):
    saved = requests.copy()
    expected = reference(values, saved)
    actual = describe((values, requests))
    assert requests == saved
    assert actual == expected, {k: (actual.get(k), expected.get(k))
                                for k in actual.keys() | expected.keys()
                                if actual.get(k) != expected.get(k)}
    assert all(type(k) is str and type(v) is int for k, v in actual.items())
    return actual


def check_window():
    for gap in (8191, 8192, 8193):
        # Two positive-length occurrences separated by a run of empty ones.
        stream = ((0, 2),) + ((1, 1),) * (gap - 1) + ((0, 2),) * 2
        rows = [stream[i:i + 80] for i in range(0, len(stream), 80)]
        stats = describe(((1, 1), rows))
        repeated = 1 + (gap <= 8192)
        assert stats["repeat_length_8192"] == 2 * repeated
        assert stats["repeats_8192"] == gap - 2 + repeated

    # Expiring the first copy must leave the second one available.
    stream = ((0, 2), (1, 1), (1, 1), (0, 2)) + ((1, 1),) * 8189 + ((0, 2),)
    rows = [stream[i:i + 80] for i in range(0, len(stream), 80)]
    assert describe(((1, 1), rows))["repeat_length_8192"] == 4


def main():
    check((0,), [])
    check((0,), [(), (), ((0, 0), (1, 1)), ((0, 1), (0, 1))])
    a = ((0, 4), (0, 4), (1, 3), (2, 4), (4, 4))
    b = ((4, 4), (0, 4), (1, 3), (0, 0))
    old = check((10**9, -10**9, -10**9, 10**9), [(), a, (), b, b])
    snapshot = old.copy()
    assert (old["total_length"], old["request_coverage"], old["tied_minima"]) == (24, 12, 7)
    check((4, 4, 3, 1), [a, a[::-1], b, b[:1], ((0, 2), (2, 4))])
    check((1,) * 513, [tuple((0, i) for i in (0, 1, 2, 8, 9, 64, 65, 512, 513))])
    check_window()
    for seed in (1, 2):
        rng = Random(seed)
        for n in range(1, 33):
            values = tuple(rng.randrange(-2, 3) for _ in range(n))
            pool = [tuple(sorted((rng.randrange(n + 1), rng.randrange(n + 1))))
                    for _ in range(16)]
            rows = [tuple(rng.choice(pool) for _ in range(rng.randrange(12)))
                    for _ in range(16)]
            check(values, rows)
    fresh = describe(((10**9, -10**9, -10**9, 10**9), [(), a, (), b, b]))
    assert fresh == snapshot and fresh is not old
    fresh.clear()
    assert old == snapshot
    print("All checks passed.")


if __name__ == "__main__":
    main()
