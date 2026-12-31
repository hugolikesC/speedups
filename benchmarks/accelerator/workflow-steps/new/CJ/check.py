"""Contract checks for deterministic playback forecasts."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def tick_all(nxt, cost, queries):
    """Advance all unfinished previews one tick at a time."""
    live = [(start, 0) for start, _ in queries]
    for tick in range(max((steps for _, steps in queries), default=0)):
        for i, (_, count) in enumerate(queries):
            if tick < count:
                pos, x = live[i]
                live[i] = (nxt[pos], x + cost[pos])
    return tuple(live)


def validate(case, n, m, horizon):
    assert type(case) is tuple and len(case) == 3
    assert all(type(part) is tuple for part in case)
    nxt, cost, queries = case
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and -1000000 <= x <= 1000000 for x in cost)
    for request in queries:
        assert type(request) is tuple and len(request) == 2
        start, count = request
        assert type(start) is int and 0 <= start < n
        assert type(count) is int and horizon // 2 <= count <= horizon
    assert not queries or queries[0][1] == horizon


def fixed(case):
    nxt, cost, queries = case
    return nxt, cost, tuple(start for start, _ in queries)


def check_library(nxt, cost):
    # Closing edges delimit consecutive cycle blocks. A retraced pose
    # sequence must cancel block by block, including any central hold.
    holds = retraces = drifts = 0
    for last, first in enumerate(nxt):
        if first > last:
            continue
        moves = cost[first:last + 1]
        if first == last:
            holds += 1
            assert moves == (0,)
        elif sum(moves) == 0:
            retraces += 1
            assert moves == tuple(-x for x in reversed(moves))
        else:
            drifts += 1
            assert all(x > 0 for x in moves) or all(x < 0 for x in moves)
    assert holds and retraces and drifts
    assert any(dest > src + 1 for src, dest in enumerate(nxt))


def check():
    # A round trip cancels. The two entrances add 4 or 8 units before
    # the same 32-unit stride. A one-shot move then holds its pose.
    hand = ((1, 2, 3, 0, 6, 6, 7, 6, 9, 9),
            (16, 24, -24, -16, 4, 8, 12, 20, -18, 0),
            ((0, 4), (2, 2), (4, 5), (5, 2), (8, 9), (1, 0), (4, 5)))
    want = ((0, 0), (0, -40), (6, 68), (7, 20), (9, -18), (1, 0), (6, 68))
    assert direct(*hand) == tick_all(*hand) == want

    for seed in (-91, 0, 1, 12, 37, 8093):
        for n in (1, 2, 3, 5, 6, 7, 10, 22, 49, 91, 173):
            for m, h in ((0, 15), (7, 0), (1, 1), (13, 12), (9, 89)):
                case = generate(seed, n, m, h)
                validate(case, n, m, h)
                assert case == generate(seed, n, m, h)
                assert fixed(case) == fixed(generate(seed, n, m, h + 103))
                replies = direct(*case)
                assert type(replies) is tuple and len(replies) == m
                assert all(type(pair) is tuple and len(pair) == 2 and
                           all(type(x) is int for x in pair) for pair in replies)
                assert replies == tick_all(*case)

    library = generate(51, 2048, 157, 13)
    check_library(*library[:2])
    other = generate(52, 2048, 157, 13)
    assert all(a != b for a, b in zip(fixed(library), fixed(other)))

    huge = generate(51, 2048, 157, 10**15)
    validate(huge, 2048, 157, 10**15)
    assert fixed(huge) == fixed(library)
    assert len({steps for _, steps in huge[2]}) > 1


if __name__ == "__main__":
    check()
