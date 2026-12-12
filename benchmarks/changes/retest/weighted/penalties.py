"""Minimum miss penalties in one known frame, preserving LRU hits and end state."""

from collections import OrderedDict
from collections.abc import Hashable
from dataclasses import dataclass
from heapq import heappop, heappush


@dataclass(frozen=True)
class Plan:
    cost: int
    misses: tuple[int, ...]
    evictions: tuple[tuple[int, Hashable], ...]
    final: tuple[Hashable, ...]


@dataclass(slots=True)
class _Arc:
    to: int
    reverse: int
    capacity: int
    cost: int


def _select(n, lanes, intervals):
    """Maximum-value subset of half-open intervals on identical lanes."""
    if lanes <= 0:
        return [False]*len(intervals)
    if lanes >= len(intervals):
        return [True]*len(intervals)
    # The whole family fits whenever no time slice is over capacity.
    delta = [0]*(n+1)
    for a, b, _ in intervals:
        delta[a] += 1
        delta[b] -= 1
    active = 0
    for change in delta:
        active += change
        if active > lanes:
            break
    else:
        return [True]*len(intervals)

    graph = [[] for _ in range(n+1)]

    def add(u, v, capacity, cost):
        edge = _Arc(v, len(graph[v]), capacity, cost)
        graph[v].append(_Arc(u, len(graph[u]), 0, -cost))
        graph[u].append(edge)
        return edge

    for t in range(n):
        add(t, t+1, lanes, 0)
    arcs = [add(a, b, 1, -value) for a, b, value in intervals]

    # Initially every positive-capacity arc points forward. Each node
    # has a zero-cost path from 0, so initialize all upper bounds at 0.
    potential = [0]*(n+1)
    for u, edges in enumerate(graph):
        for e in edges:
            if e.capacity:
                potential[e.to] = min(potential[e.to], potential[u]+e.cost)

    sent = 0
    while sent < lanes:
        dist = [None]*(n+1)
        prev = [None]*(n+1)
        dist[0] = 0
        heap = [(0, 0)]
        while heap:
            d, u = heappop(heap)
            if d != dist[u]:
                continue
            for e in graph[u]:
                if not e.capacity:
                    continue
                v = e.to
                alt = d+e.cost+potential[u]-potential[v]
                if dist[v] is None or alt < dist[v]:
                    dist[v] = alt
                    prev[v] = (u, e)
                    heappush(heap, (alt, v))

        # The chain reaches every node until all lanes have been sent.
        for v in range(n+1):
            potential[v] += dist[v]
        count = lanes-sent
        v = n
        while v:
            u, e = prev[v]
            count = min(count, e.capacity)
            v = u
        v = n
        while v:
            u, e = prev[v]
            e.capacity -= count
            graph[v][e.reverse].capacity += count
            v = u
        sent += count

    return [e.capacity == 0 for e in arcs]


def _promises(requests, penalties, capacity, initial):
    """Choose which warm residents and which just-served keys to retain."""
    n = len(requests)
    bonus = (n+1)*(1+sum(penalties))
    lru = OrderedDict.fromkeys(initial)
    last = dict.fromkeys(initial, -1)
    intervals = []
    for t, key in enumerate(requests):
        hit = key in lru
        if hit:
            lru.move_to_end(key)
        else:
            if len(lru) == capacity:
                lru.popitem(last=False)
            lru[key] = None
        if key in last and last[key]+1 < t:
            value = bonus if hit else (n+1)*penalties[t]+1
            intervals.append((last[key]+1, t, value))
        last[key] = t

    # Once a terminal key needs protection, every remaining request
    # belongs to the final LRU set. These locks always fit, for free.
    warm = set()
    keep = bytearray(n)
    for key in lru:
        if last[key] < 0:
            warm.add(key)
        else:
            keep[last[key]] = 1

    selected = _select(n, capacity-1, intervals)
    for (a, b, value), use in zip(intervals, selected):
        if not use:
            if value == bonus:
                raise ArithmeticError("a mandatory LRU interval was lost")
            continue
        if a:
            keep[a-1] = 1
        else:
            warm.add(requests[b])
    return warm, keep, tuple(lru)


def solve(requests, penalties, capacity, initial=()):
    """Plan one complete frame, minimizing penalty then the number of misses.

    Keys must have stable hash and equality. Initial and final states are
    oldest to newest. Penalties are nonnegative integers per position.
    Output positions are zero-based. Every miss admits its requested key
    and evicts exactly one resident if the cache is full.
    """
    if type(capacity) is not int or capacity < 1:
        raise ValueError("Use a positive integer capacity")
    requests, penalties, initial = tuple(requests), tuple(penalties), tuple(initial)
    if len(penalties) != len(requests) or any(type(x) is not int or x < 0 for x in penalties):
        raise ValueError("Supply a nonnegative integer penalty per request")
    if len(initial) > capacity or len(set(initial)) != len(initial):
        raise ValueError("Initial keys must be distinct and fit in the cache")
    if not requests:
        return Plan(0, (), (), initial)
    warm, keep, final = _promises(requests, penalties, capacity, initial)

    state = OrderedDict.fromkeys(initial)
    free = OrderedDict.fromkeys(x for x in initial if x not in warm)
    misses, evictions = [], []
    cost = 0
    for t, key in enumerate(requests):
        if key in state:
            state.move_to_end(key)
            free.pop(key, None)
        else:
            cost += penalties[t]
            misses.append(t)
            if len(state) == capacity:
                victim, _ = free.popitem(last=False)
                del state[victim]
                evictions.append((t, victim))
            state[key] = None
        if not keep[t]:
            free[key] = None
    if tuple(state) != final:
        raise ArithmeticError("final state differs from LRU")
    return Plan(cost, tuple(misses), tuple(evictions), final)
