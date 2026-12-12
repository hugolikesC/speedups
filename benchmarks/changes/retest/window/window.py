"""Reference simulator for a recency prefix and a contiguous future window."""

from collections import OrderedDict
from itertools import islice
from typing import NamedTuple


class Trace(NamedTuple):
    misses: tuple[int, ...]                  # zero-based request positions
    evictions: tuple[tuple[int, str], ...]   # (position, evicted ID)
    end: tuple[str, ...]                    # least to most recently used


def _victim(cache, ids, i, prefix, window):
    if type(prefix) is not int or prefix < 1:
        raise ValueError("prefix must be positive")
    if type(window) is not int or window < 0:
        raise ValueError("window must be nonnegative")
    stop = min(len(ids), i+1+window)
    latest = i
    for resident in islice(cache, min(prefix, len(cache))):
        try:
            at = ids.index(resident, i+1, stop)
        except ValueError:
            # The first unseen ID is the oldest among all tied at infinity.
            return resident
        if at > latest:
            victim, latest = resident, at
    return victim


def simulate(capacity, requests, *, initial=(), choose=(2, 1)):
    """Simulate one frame following all invalidations. IDs are plain strings.

    initial lists distinct surviving IDs, oldest first. choose is a pair
    (prefix, window), or a function of (position, resident tuple, ID tuple)
    returning such a pair at each miss when the cache is full. Use (1, 0)
    for LRU. Lengths are clipped to the available slots and future requests.
    """
    if type(capacity) is not int or capacity < 1:
        raise ValueError("capacity must be positive")
    start, ids = tuple(initial), tuple(requests)
    if any(type(x) is not str for x in start) or any(type(x) is not str for x in ids):
        raise TypeError("IDs must be plain strings")
    cache = OrderedDict.fromkeys(start)
    if len(cache) != len(start) or len(cache) > capacity:
        raise ValueError("initial IDs must be distinct and fit the cache")
    misses, evictions = [], []
    for i, request in enumerate(ids):
        if request in cache:
            cache.move_to_end(request)
            continue
        misses.append(i)
        if len(cache) == capacity:
            pair = choose(i, tuple(cache), ids) if callable(choose) else choose
            victim = _victim(cache, ids, i, *pair)
            del cache[victim]
            evictions.append((i, victim))
        cache[request] = None
    return Trace(tuple(misses), tuple(evictions), tuple(cache))


def work(trace, requests, costs, *, retire=None):
    """Sum per-ID miss charges and optional per-ID eviction charges."""
    ids = tuple(requests)
    total = sum(costs[ids[i]] for i in trace.misses)
    if retire is not None:
        total += sum(retire[x] for _, x in trace.evictions)
    return total
