"""Exact entry counts and LRU capacity thresholds for a cold batch stream."""


# The tree has one live mark per distinct ID, at its last request position.
# Node i counts marks from i through i + lowbit(i) - 1. This is a reversed
# Fenwick tree, so updates only touch the current position and earlier nodes.
def _mark(tree, i, delta):
    while i:
        tree[i] += delta
        i &= i - 1


def _rank(tree, i):
    """Number of live marks at or after i, including i itself."""
    count = 0
    while i < len(tree):
        count += tree[i]
        i += i & -i
    return count


def _kth_newest(tree, k):
    """Position of the kth newest mark, given at least k live marks."""
    pos = 0
    step = 1 << ((len(tree) - 1).bit_length() - 1)
    while step:
        right = pos + step
        if right < len(tree):
            # Search the newer half first. Skip it if it has too few marks.
            if tree[right] >= k:
                pos = right
            else:
                k -= tree[right]
        step >>= 1
    return pos


def analyze(batches, k):
    """Count calls at k and find the smallest LRU with at most the scratch total."""
    if type(k) is not int:
        raise TypeError("k must be a plain integer")
    if k <= 0:
        raise ValueError("k must be positive")

    last = {}
    tree = [0]  # Request positions start at one.
    hits = []   # hits[d] counts reuses with exactly d distinct intervening IDs.
    peak = calls = 0
    for batch in batches:
        if not batch:
            continue
        width = min(k, len(last))
        cutoff = _kth_newest(tree, k) if len(last) > k else 1
        for key in batch:
            old = last.get(key, 0)
            # Freeze the cutoff for the entire batch. A timestamp at or above
            # it belongs to an incoming entry or to an ID already served here.
            if old < cutoff:
                width += 1
                calls += 1
            if old:
                hits[_rank(tree, old) - 1] += 1
                _mark(tree, old, -1)
            else:
                hits.append(0)
            now = len(tree)
            last[key] = now
            tree.append(0)
            _mark(tree, now, 1)
        peak = max(peak, width)

    requests = len(tree) - 1
    # LRU(c) hits precisely those repeats whose one-based rank is at most c.
    needed = requests - calls
    required = 1
    for capacity, count in enumerate(hits, 1):
        needed -= count
        if needed <= 0:
            required = capacity
            break
    return dict(peak=peak, required=required, calls=calls, lru=requests - sum(hits[:k]))
