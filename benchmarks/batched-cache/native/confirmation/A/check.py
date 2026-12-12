"""Exact ordinary LRU capacity for preserving every delayed-eviction hit."""

from collections import OrderedDict
from functools import lru_cache


def threshold(batches, k):
    """Return minimum slots, peak union size, and a zero-based witness or None."""
    if type(k) is not int or k < 1:
        raise ValueError("k must be a positive integer")
    latest = {}
    needed = peak = position = 0
    witness = None
    for batch in batches:
        for key in batch:
            if key in latest:
                previous = latest[key]
                # Every key used since this hit's previous use is still here.
                distance = sum(t > previous for t in latest.values())
                if distance >= needed:
                    needed = distance + 1
                    witness = position
            latest[key] = position
            position += 1
        peak = max(peak, len(latest))
        if len(latest) > k:
            newest = sorted(latest, key=latest.get, reverse=True)[:k]
            latest = {q: latest[q] for q in newest}
    return needed, peak, witness


def ordinary_hits(word, size):
    """Observe actual hits in a cold standard-library cache, one bit per request."""
    @lru_cache(maxsize=size)
    def lookup(key):
        return None

    hits = 0
    for i, key in enumerate(word):
        before = lookup.cache_info().hits
        lookup(key)
        if lookup.cache_info().hits != before:
            hits |= 1 << i
    return hits


def delayed_hits(batches, k):
    """Independent simulation using explicit recency order and deferred removal."""
    cache = OrderedDict()
    hits = peak = i = 0
    for batch in batches:
        for key in batch:
            if key in cache:
                hits |= 1 << i
                cache.move_to_end(key)
            else:
                cache[key] = None
            i += 1
        peak = max(peak, len(cache))
        while len(cache) > k:
            cache.popitem(last=False)
    return hits, peak


def verify(batches, k, ordinary):
    needed, peak, witness = threshold(iter(batches), k)
    target, observed_peak = delayed_hits(batches, k)
    assert peak == observed_peak and 0 <= needed <= peak
    for size, hits in enumerate(ordinary):
        assert (target & ~hits == 0) == (size >= needed), (batches, k, size)
    if target:
        assert needed > 0 and witness is not None
        bit = 1 << witness
        assert (target & bit) and (ordinary[needed - 1] & bit) == 0
    else:
        assert needed == 0 and witness is None
    return needed, peak, witness


def words(labels, prefix=(), used=0):
    """First appearances take the next unused name. Only equality matters."""
    yield prefix
    if len(prefix) < len(labels):
        for i in range(used + 1):
            yield from words(labels, prefix + (labels[i],), max(used, i + 1))


def exhaustive():
    count = 0
    for word in words(("", "a", "A", "é", "e\u0301", "\0")):
        distinct = len(set(word))
        ordinary = [ordinary_hits(word, m) for m in range(distinct + 1)]
        for cuts in range(1 << max(0, len(word) - 1)):
            batches = [[]]
            for i, key in enumerate(word):
                if i and cuts & (1 << (i - 1)):
                    batches.append([])
                batches[-1].append(key)
            padded = [[]]
            for batch in batches:
                padded.extend((batch, []))
            for k in range(1, distinct + 2):
                answer = verify(batches, k, ordinary)
                assert verify(padded, k, ordinary) == answer
                count += 2
    return count


def examples():
    assert threshold([], 16) == threshold([[], []], 16) == (0, 0, None)
    assert threshold([["a", "b"], [], ["a"]], 1) == (0, 2, None)
    assert threshold([["a", "a", "b", "c"]], 1) == (1, 3, 1)
    # Equal hit counts can hide a different hit at the last position.
    batches = [list("ab"), list("abca")]
    target, _ = delayed_hits(batches, 1)
    ordinary = ordinary_hits("ababca", 2)
    assert target.bit_count() == ordinary.bit_count() == 2 and target != ordinary
    assert threshold(batches, 1) == (3, 3, 5)

    for k in (1, 2, 16, 64):
        for p in (1, k, k + 7):
            ids = [str(i) for i in range(p)]
            batches = [ids[:k], [], ids[k:] + [ids[0]]]
            ordinary = [ordinary_hits(ids + [ids[0]], m) for m in range(p + 1)]
            assert verify(batches, k, ordinary) == (p, p, p)


if __name__ == "__main__":
    examples()
    print(f"OK, {exhaustive()} exhaustive stream and K combinations plus examples")
