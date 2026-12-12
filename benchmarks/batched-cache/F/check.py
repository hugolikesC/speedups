"""Compare work, boundary order and answer types with ordinary LRU."""

from argparse import ArgumentParser
from collections import Counter, OrderedDict
from itertools import count, permutations, product
from random import Random
from sys import getrefcount
from unittest.mock import patch

if __package__:
    from . import candidate
else:
    import candidate


def answer(key):
    return {"": None, "0": 0, "raw": b"", "big": 10**40}.get(key, key)


def ordinary(order, ids, k):
    """Most recently used last. Update the list and count ordinary misses."""
    misses = Counter()
    for key in ids:
        if key in order:
            order.remove(key)
        else:
            misses[key] += 1
            if len(order) == k:
                order.pop(0)
        order.append(key)
    return misses


def exact(out, ids):
    assert type(out) is list and len(out) == len(ids)
    for value, key in zip(out, ids):
        expected = answer(key)
        assert type(value) is type(expected) and value == expected


def boundary(initial, ids, k):
    order = list(initial)
    allowance = ordinary(order, ids, k)
    resident = OrderedDict.fromkeys(initial)
    calls = Counter()

    def work(key):
        calls[key] += 1
        return answer(key)

    def cache(key):
        if key in resident:
            resident.move_to_end(key)
            return answer(key)
        if len(resident) == k:
            resident.popitem(last=False)
        resident[key] = None
        return work(key)

    values = dict.fromkeys(ids, candidate._EMPTY)
    exact(candidate._scratch(work, cache, k, ids, values), ids)
    assert list(resident) == order
    assert calls <= allowance
    assert calls == ordinary(list(initial), dict.fromkeys(ids), k)


def stream(k, tick):
    ring = [str(i) for i in range(k)] + [""]
    pages = [[], ring * 2, ring * 2, ["raw", "", "big"], ring * 18, [],
             ring[::-1] * 2, ["", "0", "raw", "big", "🐝"]] + [ring * 2] * 19
    buffer, previous, order = [], [], []
    pending = False
    calls = Counter()

    def work(key):
        assert pending
        calls[key] += 1
        return answer(key)

    work.cache_info = "ordinary metadata"

    def source():
        nonlocal pending
        for page in pages:
            assert not pending, "read ahead"
            buffer[:] = page
            pending = True
            yield buffer
        assert not pending

    with patch.object(candidate, "clock", count(0, tick).__next__):
        it = candidate.run(work, source(), k)
        assert iter(it) is it
        refs = getrefcount(buffer)
        for i, page in enumerate(pages):
            calls.clear()
            allowance = ordinary(order, page, k)
            out = next(it)
            assert pending and buffer == page and getrefcount(buffer) == refs
            pending = False
            exact(out, page)
            assert calls <= allowance
            if i == 2:
                assert sum(calls.values()) == (len(page) if tick == 1 else len(ring))
            assert out is not buffer and all(out is not old for old in previous)
            out[:] = ["edited"]
            previous.append(out)
            buffer.clear()
        end = object()
        assert next(it, end) is end and all(old == ["edited"] for old in previous)


def main(extended=False):
    # Without promoting the shared key, inserting c would evict a.
    boundary(["a", "b"], list("abaca"), 2)
    alphabet = "abcd" if extended else "abc"
    limit = 6 if extended else 5
    tested = 0
    for k in range(1, len(alphabet)):
        sizes = range(k + 1) if extended else (k,)
        starts = [p for n in sizes for p in permutations(alphabet + "!", n)]
        for size in range(k + 1, limit + 1):
            for word in product(alphabet, repeat=size):
                if len(set(word)) > k:
                    for initial in starts:
                        boundary(initial, list(word), k)
                        tested += 1
    print(f"Checked {tested} short word and initial cache pairs")

    rng = Random(314159)
    for k in (1, 2, 3, 16, 64):
        names = ["", "raw", "0", "big", "ß"] + [str(i + 1) for i in range(3 * k)]
        for _ in range(100):
            initial = rng.sample(names, rng.randrange(k + 1))
            ids = rng.sample(names, k + 1) + rng.choices(names, k=rng.randrange(8 * k))
            rng.shuffle(ids)
            boundary(initial, ids, k)
        for tick in (1, 10**8):
            stream(k, tick)
    print("PASS exact outputs, bounded work, LRU order and one-pass ownership")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--extended", action="store_true", help="expand short word coverage")
    main(parser.parse_args().extended)
