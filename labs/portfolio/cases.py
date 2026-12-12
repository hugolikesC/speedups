"""Three unrelated Python operations with interchangeable implementations."""

from bisect import bisect_right
from heapq import nsmallest
import re
from typing import NamedTuple


class Case(NamedTuple):
    make: object
    methods: tuple
    shape: object


def by_sorting(request):
    data, k = request
    return sorted(data)[:k]


def by_heap(request):
    data, k = request
    return nsmallest(k, data)


def topk(rng, large):
    return tuple(rng.randrange(-3000, 3001) for _ in range(1536)), (384 if large else 8)


def by_scan(request):
    population, queries = request
    return tuple(q in population for q in queries)


def by_table(request):
    population, queries = request
    table = set(population)
    return tuple(q in table for q in queries)


def by_matches(request):
    population, queries = request
    matches = set(queries).intersection(population)
    return tuple(q in matches for q in queries)


def membership(rng, large):
    pool = tuple(rng.randrange(4096) for _ in range(1024))
    queries = tuple(rng.choice(pool) if rng.randrange(2) else rng.randrange(4096)
                    for _ in range(64 if large else 2))
    return pool, queries


def by_literals(request):
    pages, words, _ = request
    result = 0
    for page in pages:
        for word in words:
            if word in page:
                result += 1
                break
    return result


def by_pattern(request):
    pages, _, pattern = request
    search = pattern.search
    return sum(search(page) is not None for page in pages)


def _patterns(codes):
    terms = tuple(f"status={code} " for code in codes)
    return terms, re.compile("|".join(map(re.escape, terms)) if terms else r"(?!)")


_SMALL = _patterns([404])
_LARGE = _patterns([400, 401, 402, 403, 404, 405, 406, 407, 408, 409, 410, 411,
                    412, 413, 414, 415, 416, 417, 418, 421, 422, 423, 424, 425,
                    426, 428, 429, 431, 451, 500, 501, 502, 503, 504, 505, 506,
                    507, 508, 510, 511])
_LINES = tuple(f"time={j:04d} status={200 + j % 5} bytes={j * 53} elapsed={j % 51} "
               f"component=images format=thumbnail cache=hit worker={j % 14}\n"
               for j in range(128))


def search(rng, large):
    pages = []
    for _ in range(16):
        lines = rng.choices(_LINES, k=16)
        if rng.randrange(3) == 0:
            i = rng.randrange(len(lines))
            lines[i] = re.sub("status=[0-9]+ ", rng.choice(_LARGE[0]), lines[i])
        pages.append("".join(lines))
    terms, pattern = _LARGE if large else _SMALL
    return tuple(pages), terms, pattern


def by_bisection(request):
    events, observations = request
    return [bisect_right(events, t) - 1 for t in observations]


def by_cursor(request):
    events, observations = request
    i, n, output = 0, len(events), []
    for t in observations:
        while i < n and events[i] <= t:
            i += 1
        output.append(i - 1)
    return output


def asof(rng, large):
    events = tuple(sorted(rng.randrange(10_000) for _ in range(2048)))
    observations = tuple(sorted(rng.randrange(10_000) for _ in range(2048 if large else 32)))
    return events, observations


CASES = {
    "topk": Case(topk, (by_sorting, by_heap), lambda q: q[1]),
    "membership": Case(membership, (by_scan, by_table, by_matches), lambda q: len(q[1])),
    "search": Case(search, (by_literals, by_pattern), lambda q: len(q[1])),
    "asof": Case(asof, (by_bisection, by_cursor), lambda q: len(q[1])),
}
