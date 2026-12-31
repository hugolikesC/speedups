"""Check catalogue structure, pocket selection and exact signed totals."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import _placements, direct, generate


def schema(batch, n, m, horizon):
    assert type(batch) is tuple and len(batch) == 3
    nxt, cost, queries = batch
    assert type(nxt) is type(cost) is type(queries) is tuple
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    # The widest gap spans four 12 mm pockets. Rounding costs at most half.
    assert all(type(c) is int and -24 <= c <= 24 for c in cost)
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        x, steps = pair
        assert type(x) is type(steps) is int
        assert 0 <= x < n and horizon // 2 <= steps <= horizon
    if m:
        assert queries[0][1] == horizon


def walk(nxt, cost, start, remaining):
    total = 0
    while remaining:
        start, total = nxt[start], total + cost[start]
        remaining -= 1
    return start, total


def check_answers(batch):
    nxt, cost, queries = batch
    answers = direct(*batch)
    assert type(answers) is tuple and len(answers) == len(queries)
    for query, answer in zip(queries, answers):
        assert type(answer) is tuple and len(answer) == 2
        assert type(answer[0]) is type(answer[1]) is int
        assert answer == walk(nxt, cost, *query)


def physical_step(gaps, pitch, pocket):
    # Unroll actual fabric past the desired point, including whole repeats.
    distance = 0
    while distance < pitch:
        prior, previous = pocket, distance
        distance += gaps[pocket]
        pocket += 1
        if pocket == len(gaps):
            pocket = 0
    if distance - pitch <= pitch - previous:
        return pocket, distance - pitch
    return prior, previous - pitch


def check_layout():
    # Usable pockets at 0, 10, 30 and 40 mm repeat every 50 mm. From 30,
    # a pitch of 165 lands halfway between 190 and 200, so we take 200.
    gaps = (10, 20, 10, 10)
    nxt = (1, 2, 0, 1)
    cost = (-5, 5, 5, 5)
    assert tuple(_placements(gaps, 165)) == tuple(zip(nxt, cost))
    # Four moves from 3 visit 3, 1, 2 and 0, charging 5 + 5 + 5 - 5.
    queries = ((3, 4), (0, 1), (0, 3), (3, 0), (2, 2), (3, 4))
    expected = ((1, 10), (1, -5), (0, 5), (3, 0), (1, 0), (1, 10))
    assert direct(nxt, cost, queries) == expected
    check_answers((nxt, cost, queries))

    for layout in ((8,), (12, 48), gaps, (8,) * 29, (10, 10, 40, 10) * 6):
        for pitch in range(152, 271):
            expected = tuple(physical_step(layout, pitch, i) for i in range(len(layout)))
            assert tuple(_placements(layout, pitch)) == expected


def check_batch(seed, n, m, horizon, other):
    batch = generate(seed, n, m, horizon)
    schema(batch, n, m, horizon)
    assert batch == generate(seed, n, m, horizon)
    changed = generate(seed, n, m, other)
    schema(changed, n, m, other)
    assert batch[:2] == changed[:2]
    assert tuple(x for x, _ in batch[2]) == tuple(x for x, _ in changed[2])
    return batch


def main():
    check_layout()
    count = 0
    for seed in (-23, 0, 1, 7, 52, 2**90 + 45):
        for n in (1, 2, 5, 11, 12, 17, 47, 76, 109, 185):
            for horizon in (0, 1, 2, 9, 55):
                m = (0, 1, 7, 16, 31)[(seed + n + horizon) % 5]
                batch = check_batch(seed, n, m, horizon, horizon + 7)
                check_answers(batch)
                count += 1
    left = generate(19, 191, 45, 31)
    right = generate(20, 191, 45, 31)
    assert all(a != b for a, b in zip(left, right))
    # Long horizons exercise generation only.
    for n, m in ((1, 1), (67, 0), (351, 103)):
        check_batch(23, n, m, 10**15, 0)
    print("Passed", count, "small batches plus layout and long-horizon checks")


if __name__ == "__main__":
    main()
