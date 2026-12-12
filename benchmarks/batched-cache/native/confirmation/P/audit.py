"""Count evaluator calls from last-use positions, without running an evaluator."""


def counts(batches, k):
    """Return call counts and peak distinct working set for a cold stream."""
    if type(k) is not int:
        raise TypeError("k must be a plain integer")
    if k < 1:
        raise ValueError("k must be positive")

    last = {}
    ranks = {}
    live = direct = chain = 0
    peak = 1
    for batch in batches:
        if type(batch) is not list:
            raise TypeError("each batch must be a plain list")
        # One set bit at each ID's last position. The immutable snapshot
        # preserves the whole incoming order while the live mask changes.
        entry = live
        carried = min(k, len(last))
        new = 0
        for key in batch:
            if type(key) is not str:
                raise TypeError("IDs must be plain strings")
            pos = last.get(key)
            if pos is None:
                new += 1
            else:
                # The number of newer distinct IDs is the zero-based rank.
                rank = (live >> (pos + 1)).bit_count()
                ranks[rank] = ranks.get(rank, 0) + 1
                # On a second use in this batch, pos is beyond all entry bits.
                if (entry >> (pos + 1)).bit_count() >= k:
                    new += 1
                live ^= 1 << pos
            last[key] = direct
            live |= 1 << direct
            direct += 1
        chain += new
        peak = max(peak, carried + new)

    def misses(capacity):
        return len(last) + sum(n for r, n in ranks.items() if r >= capacity)

    return dict(direct=direct, lru=misses(k), larger=misses(peak),
                unlimited=len(last), chain=chain, peak=peak)
