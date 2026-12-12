"""Untimed checks for the two generated applications."""

from collections import Counter
from itertools import combinations

import cases


def _table(pool, days):
    # Independently reconstruct each club's record from its own games.
    rows = []
    for club in range(1, 9):
        scores = [(a, b) if i == club else (b, a)
                  for games in days for i, j, a, b in games if club in (i, j)]
        assert len(scores) == len(days)
        wins = sum(a > b for a, b in scores)
        draws = sum(a == b for a, b in scores)
        diff = sum(a - b for a, b in scores)
        rows.append((3 * wins + draws, diff, sum(a for a, b in scores), -club))
    assert sum(row[1] for row in rows) == 0
    return "|".join("%s%d %d %+d %d" % (pool, -neg, points, diff, goals)
                    for points, diff, goals, neg in sorted(rows, reverse=True))


def _check_pools(seed, batches):
    book = cases.pool_results(seed)
    assert len(book) == 12 and len(batches) == 14
    expected = {}
    for name, rounds in zip("ABCDEFGHIJKL", book):
        assert len(rounds) == 7
        pairs = []
        for day, games in enumerate(rounds, start=1):
            assert sorted(t for game in games for t in game[:2]) == list(range(1, 9))
            for i, j, a, b in games:
                assert 0 <= a <= 4 and 0 <= b <= 4
                pairs.append(tuple(sorted((i, j))))
            expected[f"{name}/{day}"] = _table(name, rounds[:day])
        assert sorted(pairs) == list(combinations(range(1, 9), 2))
    for pos, batch in enumerate(batches):
        day = pos // 2 + 1
        assert Counter(batch) == {f"{p}/{day}": 4 if pos % 2 == 0 else 8
                                  for p in "ABCDEFGHIJKL"}
    return expected


def _check_courts(batches):
    phases = ["H1"] * 10 + ["HT"] * 3 + ["H2"] * 9 + ["FT"]
    assert len(batches) == 7 * len(phases)
    seen_pairs, expected = set(), {}
    for start in range(0, len(batches), len(phases)):
        previous = {}
        for tick, phase in enumerate(phases):
            batch = batches[start + tick]
            assert len(batch) == 6
            teams = []
            for court, key in enumerate(batch):
                home, away, a, b, label = key.split("/")
                assert label == phase
                teams.extend([home, away])
                scores = int(a), int(b)
                if tick == 0:
                    pair = tuple(sorted((home, away)))
                    assert pair not in seen_pairs and scores == (0, 0)
                    seen_pairs.add(pair)
                else:
                    x, y, old = previous[court]
                    assert (x, y) == (home, away)
                    limit = 0 if tick in (11, 12) else 4
                    assert all(0 <= new - prior <= limit for new, prior in zip(scores, old))
                previous[court] = home, away, scores
                text = home + " " + a.rjust(2) + "-" + b.ljust(2) + " " + away + " " + label
                expected[key] = text.encode("ascii")
            assert sorted(teams) == [f"H{i:02d}" for i in range(1, 13)]
    return expected


def _check(seed):
    streams = list(cases.cases(seed))
    replay = list(cases.cases(seed))
    names = ["m-pool-standings", "m-handball-display"]
    assert [s[0] for s in streams] == [s[0] for s in replay] == names
    for entry, duplicate in zip(streams, replay):
        assert type(entry) is tuple and len(entry) == 3
        name, evaluate, batches = entry
        assert type(name) is str and type(batches) is list
        assert batches == duplicate[2] and batches is not duplicate[2]
        assert all(type(b) is list and b for b in batches)
        assert len({id(b) for b in batches}) == len(batches)
        keys = [key for batch in batches for key in batch]
        assert 450 <= len(keys) <= 1800 and all(type(key) is str for key in keys)
        expected = (_check_pools(seed, batches) if name == names[0]
                    else _check_courts(batches))
        for fn, order in ((evaluate, keys), (duplicate[1], reversed(keys))):
            for key in order:
                result = fn(key)
                assert type(result) is type(expected[key]) and result == expected[key]
        print(seed, name, len(batches), "batches,", len(keys), "requests,",
              len(expected), "distinct IDs")
    return [s[2] for s in streams]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("checks require assertions")
    a = _check(325741)
    b = _check(918353)
    assert all(x != y for x, y in zip(a, b))
    print("All checks passed.")
