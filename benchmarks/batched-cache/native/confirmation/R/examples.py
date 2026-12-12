"""Evaluator calls for delayed eviction and a built-in LRU of equal peak size."""
from collections import OrderedDict
from functools import lru_cache


def compare(k, batches):
    """Return peak entries and each policy's one-based miss positions."""
    stream = [list(batch) for batch in batches]  # replay after finding the peak
    resident = OrderedDict()
    delayed, larger = [], []
    peak = position = 0
    for batch in stream:
        for key in batch:
            position += 1
            if key in resident:
                resident.move_to_end(key)
            else:
                delayed.append(position)
                resident[key] = key
        peak = max(peak, len(resident))
        while len(resident) > k:
            resident.popitem(last=False)

    @lru_cache(maxsize=peak)
    def lookup(key):
        larger.append(position)
        return key

    position = 0
    for batch in stream:
        for key in batch:
            position += 1
            lookup(key)
    return peak, tuple(delayed), tuple(larger)


def examples():
    yield "singletons", 1, [["a"], ["b"], ["a"]]
    yield "reuse first", 2, [list("abcd"), list("aecd")]
    yield "insert first", 2, [list("abcd"), list("eacd")]


def repeated(width, count):
    keys = [str(i) for i in range(width)]
    return [keys.copy() for _ in range(count)]


if __name__ == "__main__":
    print("Example         K   P   chain   LRU(P)")
    for label, k, batches in [*examples(), ("five passes", 2, repeated(4, 5))]:
        p, a, b = compare(k, batches)
        print(f"{label:14} {k:2}  {p:2}  {len(a):6}   {len(b):6}")
