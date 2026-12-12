"""Independent eviction, capacity, optimality and stream checks."""
from functools import cache
from itertools import product
from random import Random

if __package__:
    from .candidate import _Policy, run
else:
    from candidate import _Policy, run


@cache
def _minimum(batch, held, k):
    """Try every legal eviction, with no LRU or terminal requirements."""
    if not batch:
        return 0
    q, tail = batch[0], batch[1:]
    if q in held:
        return _minimum(tail, held, k)
    added = held | {q}
    if len(held) < k:
        return 1 + _minimum(tail, added, k)
    return 1 + min(_minimum(tail, added - {victim}, k) for victim in held)


def _audit(k, batches):
    """Track exact miss positions using a fresh, equal bytes object per call."""
    lru, latest, calls = [], {}, []

    def load(q):
        # A compulsory miss has a free slot before the evaluator is called.
        keys = list(policy.resident) + [batch[j] for j in policy.pending]
        assert len(keys) == len(set(keys)) < k and q not in keys
        value = ("result/" + q).encode()
        calls.append((q, value))
        return value

    policy = _Policy(load, k)
    for batch in batches:
        before = batch.copy()
        calls.clear()
        out = policy(batch)
        assert batch == before and type(out) is list and len(out) == len(batch)
        oracle = lru.copy()
        used = 0
        for i, q in enumerate(batch):
            # Plain LRU and an independent farthest-next scan with oldest ties.
            lru_hit = q in lru
            if lru_hit:
                lru.remove(q)
            elif len(lru) == k:
                lru.pop(0)
            lru.append(q)

            def next_use(key):
                try:
                    return batch.index(key, i + 1)
                except ValueError:
                    return len(batch)

            miss = q not in oracle
            if miss:
                assert not lru_hit
                if len(oracle) == k:
                    oracle.remove(max(oracle, key=next_use))
            else:
                oracle.remove(q)
            oracle.append(q)

            # Equal values alone could hide a miss shifted to a later repeat.
            assert (out[i] is not latest.get(q)) == miss
            if miss:
                key, value = calls[used]
                used += 1
                assert key == q and value is out[i]
                latest[q] = value
            assert out[i] is latest[q]
        assert used == len(calls)
        assert not policy.pending and list(policy.resident) == oracle == lru
        assert all(policy.resident[q] is latest[q] for q in lru)
    return len(calls)  # Miss count in the final batch.


def _exhaustive():
    count = 0
    for k in (1, 2, 3):
        alphabet = "abcd"[:k + 1]
        for fill in range(k + 1):
            start = list(alphabet[:fill])
            for length in range(6):
                for batch in product(alphabet, repeat=length):
                    misses = _audit(k, [start, list(batch)])
                    assert misses == _minimum(batch, frozenset(start), k)
                    count += 1
    _minimum.cache_clear()
    return count


def _longer():
    # The farthest pending position can come from the incoming cache.
    assert _audit(2, [list("ab"), list("acab")]) == 2
    assert _audit(2, [list("abacba")]) == 4
    rng = Random(76307)
    for k in (1, 2, 4, 16, 64):
        keys = [str(i) for i in range(3 * k + 1)]
        batches = [[], keys[:k], keys[-1:] + keys[:k - 1], keys[:k + 1] * 6,
                   keys[:2 * k] * 2, keys, [], list(reversed(keys))]
        for _ in range(30):
            pool = keys[:rng.choice((k, k + 1, 2 * k, len(keys)))]
            batches.append(rng.choices(pool, k=rng.randrange(5 * k + 2)))
        _audit(k, batches)


def _public_api():
    values = {"": None, "a": 0, "b": b"", "c": "0", "d": -(1 << 90)}
    rows = [[], [""], ["a", "a", "b", ""], list("cdabc"), [], list("abadc")] * 3
    for k in (1, 3, 16, 64):
        allowed = 0

        def source():
            buf = []
            for i, ids in enumerate(rows):
                assert i == allowed
                buf[:] = ids
                yield buf
                assert buf == ids
            assert allowed == len(rows)

        it = run(values.__getitem__, source(), k)
        assert iter(it) is it
        kept = []
        for i, ids in enumerate(rows):
            allowed = i
            out = next(it)
            assert type(out) is list and len(out) == len(ids)
            for value, q in zip(out, ids):
                assert type(value) is type(values[q]) and value == values[q]
            if i % 3 == 1:
                out[:] = ["changed by caller"]
            kept.append((out, out.copy()))
        allowed = len(rows)
        assert next(it, None) is None
        assert len({id(row) for row, _ in kept}) == len(rows)
        assert all(row == saved for row, saved in kept)
    assert list(run(values.__getitem__, iter(()), 2)) == []


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions to run the checks")
    count = _exhaustive()
    _longer()
    _public_api()
    print(f"Passed {count} small optimality checks, longer streams and ownership tests")
