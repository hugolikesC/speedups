"""Replay the timetable against a fresh recursive memo on every page."""
import random

if __package__:
    from .workload import cases, special
else:
    from workload import cases, special


def _scalar(value):
    return value is None or (type(value) is int and -10**18 <= value <= 10**18)


def _reference(slots, count, compute, requests):
    memo, heights, reads = {}, {}, set()
    hits = 0

    def read(i):
        assert type(i) is int and 0 <= i < len(slots)
        reads.add(i)
        return slots[i]

    def ask(q):
        assert type(q) is int and 0 <= q < count
        if q in memo:
            return memo[q]
        height = 1

        def child(p):
            nonlocal height, hits
            assert type(p) is int and 0 <= p < q
            hits += int(p in memo)
            value = ask(p)
            height = max(height, 1 + heights[p])
            return value

        value = compute(q, read, child)
        assert _scalar(value) and height <= 24
        heights[q] = height
        memo[q] = value
        return value

    answers = tuple(ask(q) for q in requests)
    return answers, memo.keys(), reads, max(heights.values(), default=0), hits


def _compare(board, slots, count, compute, edits, requests):
    assert type(edits) is dict and type(requests) is tuple and len(requests) <= 256
    for i, value in edits.items():
        assert type(i) is int and 0 <= i < len(slots) and _scalar(value)
        slots[i] = value
    result = _reference(slots, count, compute, requests)
    patch = edits.copy()
    actual = board.apply(patch, requests)
    assert patch == edits
    patch.clear()
    assert type(actual) is tuple and actual == result[0] and all(map(_scalar, actual))
    return result


def _probe(initial, count, compute, other, old):
    # A tiny hand-checkable trip. Timetable spacing is 100 s, travel takes 90 s.
    board = special(initial, count, compute)
    state = list(initial)
    patch = {0: 0, 64: 0}
    for j in range(1, 13):
        patch[64 + j] = 100 * j
        patch[76 + j] = 90
    page = (39, 38, 51, 39, 0)  # Stops 7 and 6, lateness at 7, repeat, banner.

    retained = other.apply({}, page)
    assert retained == old

    def play(changes, requests=page):
        return _compare(board, state, count, compute, changes, requests)[0]

    assert play(patch, ()) == ()
    assert play({1: 300}) == (700, 600, 0, 700, None)
    assert play({0: 1}) == (800, None, 100, 800, 300)
    assert play({82: 180, 83: 140}, ()) == ()
    assert play({0: 0}) == (820, 680, 120, 820, None)
    assert play({64: None}) == (None,) * 5
    # A longer link to stop 5 is invisible until the trip resumes.
    assert play({0: 1, 81: 150}, ()) == ()
    assert play({}) == (None, None, None, None, 300)
    assert play({1: 330, 64: 0, 0: 1}, (39,)) == (880,)
    assert play({0: 1}, ()) == ()
    assert play({}) == (880, None, 180, 880, 330)

    # Revisit every question in reverse order, including untouched lines.
    for end in range(count, 0, -256):
        play({}, tuple(range(end - 1, max(0, end - 256) - 1, -1)))
    assert other.apply({}, page) == retained == old


def _check(seed):
    data = cases(seed)
    assert list(data) == ["transit-board"] and data == cases(seed)
    initial, count, compute, frames = data["transit-board"]
    assert type(initial) is tuple and all(map(_scalar, initial))
    assert 1100 <= len(initial) <= 16384 and type(count) is int and 1100 <= count <= 16384
    assert 64 <= len(frames) <= 160
    n = sum(len(req) for _, req in frames)
    assert 1800 <= n <= 20000

    board = special(initial, count, compute)
    slots = list(initial)
    seen, read = set(), set()
    reached = height = hits = 0
    for edits, requests in frames:
        _, keys, inputs, depth, reused = _compare(board, slots, count, compute, edits, requests)
        reached += len(keys)
        hits += reused
        height = max(height, depth)
        seen.update(keys)
        read.update(inputs)
    assert reached <= 80000 and len(seen) == count and hits > 0
    old = _reference(slots, count, compute, (39, 38, 51, 39, 0))[0]
    _probe(initial, count, compute, board, old)
    print(f"seed {seed} | {n} requests | {reached} reached pairs | {len(seen)} questions "
          f"| {len(read)} inputs read | depth {height} | {hits} nested memo hits")


def check():
    if not __debug__:
        raise RuntimeError("Run without -O")
    state = random.getstate()
    for seed in (1, 2):
        _check(seed)
    assert random.getstate() == state


if __name__ == "__main__":
    check()
