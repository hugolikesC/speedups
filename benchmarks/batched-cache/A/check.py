"""Independent finite checks for the batch work bounds. Run python3 -B check.py."""

from random import Random

from bounds import Work, analyze, frame, lower_bound, totals


def patterns(labels, used, remaining, prefix=()):
    """All equality patterns, with warm IDs already named in recency order."""
    yield prefix
    if remaining:
        for i in range(used + 1):
            yield from patterns(labels, max(used, i + 1), remaining - 1, prefix + (labels[i],))


def endings(start, requests, k):
    """Dynamic program over every victim, with no next-use information."""
    states = {start: 0}
    for q in requests:
        next_states = {}
        for order, cost in states.items():
            if q in order:
                choices = [order.index(q)]
            elif len(order) == k:
                cost += 1
                choices = range(k)
            else:
                cost += 1
                choices = [len(order)]
            for i in choices:
                after = order[:i] + order[i + 1:] + (q,)
                if after not in next_states or cost < next_states[after]:
                    next_states[after] = cost
        states = next_states
    return states


def demand(start, requests):
    """Count scratch misses and materialize the open gaps as position masks."""
    present = list(start)
    gaps = []
    scratch = 0
    for i, q in enumerate(requests):
        if q in present:
            present.remove(q)
            prior = max((p for p in range(i) if requests[p] == q), default=-1)
            gaps.append(sum(1 << j for j in range(prior + 1, i)))
        else:
            scratch += 1
        present.append(q)
    width = max((1 + sum(bool(g & (1 << j)) for g in gaps)
                 for j in range(len(requests))), default=0)
    return scratch, tuple(present), gaps, width


def point_scores(gaps, n):
    """Maximize the number of different gaps touched at each subset size."""
    scores = [0] * (n + 1)
    for subset in range(1 << n):
        hit = sum(bool(g & subset) for g in gaps)
        size = subset.bit_count()
        scores[size] = max(scores[size], hit)
    return scores


def exhaustive():
    # The warm prefix and requests together have at most seven positions.
    labels = ("", "a", "A", "é", "e\u0301", "q\0r", "7")
    tests = strict = separated = 0
    for warm in range(len(labels) + 1):
        start = labels[:warm]
        for row in patterns(labels, warm, len(labels) - warm):
            scratch, recency, gaps, width = demand(start, row)
            scores = point_scores(gaps, len(row))
            for k in range(max(1, warm), len(labels) + 1):
                end = recency[-k:]
                states = endings(start, row, k)
                optimum = min(states.values())
                assert states[end] == optimum
                # A request hits LRU iff its ID occurs in the last k distinct IDs.
                lru = sum(q not in list(dict.fromkeys(reversed(start + row[:i])))[:k]
                          for i, q in enumerate(row))
                wanted = Work(len(row), lru, optimum, scratch)
                got = frame(list(row), k, start)
                assert got.work == wanted and got.end == end, (k, start, row, got)
                assert got.width == width and (width <= k) == (optimum == scratch)
                dual = max(hit - (k - 1) * size for size, hit in enumerate(scores))
                assert optimum == scratch + dual
                assert got.points == tuple(sorted(set(got.points)))
                mask = sum(1 << (p - 1) for p in got.points)
                paid = sum(bool(g & mask) for g in gaps) - (k - 1) * len(got.points)
                assert paid == dual
                assert lower_bound(row, k, got.points, start) == optimum
                assert lower_bound(row, k, (), start) == scratch
                assert got.work.compulsory_saved == lru - optimum
                assert got.work.scratch_saved == lru - scratch
                tests += 1
                strict += optimum > scratch
                separated += scratch < optimum < lru
    return tests, strict, separated


def point_dp(start, row, k):
    """Maximize the point bound by last selected point, without any cache."""
    gaps = []
    last = dict.fromkeys(start, 0)
    for right, q in enumerate(row, 1):
        if q in last:
            gaps.append((last[q], right))
        last[q] = right

    best = [0]  # Point zero stands for an empty selection.
    for j in range(1, len(row) + 1):
        starts = [0] * j
        for left, right in gaps:
            if left < j < right:
                starts[left] += 1
        # If i was the preceding point, only starts at or after i are new.
        gain = 1 - k
        choices = []
        for i in range(j - 1, -1, -1):
            gain += starts[i]
            choices.append(best[i] + gain)
        best.append(max(choices))
    return len(row) - len(gaps) + max(best)


def larger_checks():
    rng = Random(7391)
    count = 0
    for k in (1, 3, 16, 64):
        ids = [str(i) for i in range(2 * k + 1)]
        for warm in (0, k // 2, k):
            for _ in range(3):
                start = tuple(rng.sample(ids, warm))
                row = rng.choices(ids, k=3 * k + 17)
                got = frame(row, k, start)
                assert got.work.compulsory == point_dp(start, row, k)
                assert got.work.scratch == len(set(row).difference(start))
                count += 1
    return count


def certificate_checks():
    # Test the public verifier on loose bounds too, including endpoint cuts.
    start = ("a", "b")
    row = list("cabacbab")
    scratch, _, gaps, _ = demand(start, row)
    for mask in range(1 << len(row)):
        points = [i + 1 for i in range(len(row)) if mask & (1 << i)]
        covered = sum(bool(mask & gap) for gap in gaps)
        for k in (2, 3, 4):
            excess = max(0, covered - (k - 1) * len(points))
            assert lower_bound(row, k, reversed(points + points), start) == scratch + excess


def stream_checks():
    rows = [["a", "b"], [], ["c", "a", "b"], ["b"], ["c", "b"]]
    ready = True
    shared = []

    def source():
        nonlocal ready
        for row in rows:
            assert ready, "read ahead"
            ready = False
            shared[:] = row
            yield shared
        assert ready

    proofs = analyze(source(), 2)
    start = ()
    for row in rows:
        proof = next(proofs)
        assert not ready and shared == row
        shared.clear()
        assert proof == frame(row, 2, start)
        start = proof.end
        ready = True
    assert next(proofs, None) is None
    assert totals(iter([]), 2) == Work(0, 0, 0, 0)
    assert totals(iter(rows[:3]), 2) == Work(5, 5, 4, 3)
    # A cut changes the optimum. A later batch cannot rescue a dead ID.
    assert totals([list("abc"), ["a"]], 2) == Work(4, 4, 4, 4)
    assert totals([list("abca")], 2) == Work(4, 4, 3, 3)
    assert frame(["c"], 2, ("a", "b")).end == ("b", "c")
    assert frame(list("ababab"), 1).points == (2, 3, 4, 5)
    for k in (1, 2, 16, 64):
        warm = tuple(str(i) for i in range(k))
        strict = frame(["new", *warm], k, warm)
        assert strict.end == warm and strict.points == (1,)
        assert strict.work == Work(k + 1, k + 1, 2, 1)
        assert strict.width == k + 1
        unique = frame([str(i) for i in range(3 * k)], k)
        assert unique.width == 1 and unique.work.compulsory == unique.work.scratch


if __name__ == "__main__":
    stream_checks()
    certificate_checks()
    cases, strict, separated = exhaustive()
    extra = larger_checks()
    print(f"OK — {cases} frame checks, {strict} strict gaps, "
          f"{separated} with scratch < compulsory < LRU, {extra} point-DP checks")
