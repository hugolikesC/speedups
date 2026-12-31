"""Prepare link reachability requests from documentation entrances to benchmarks."""

from collections import deque
import re


_MAX_EDGES = 49_152
_MAX_PAIRS = 1_024
_ENTRIES = (
    "readme", "index", "overview", "contents", "table of contents",
    "introduction", "quickstart", "quick start", "getting started",
)
_BENCHMARK = re.compile(r"(?<![a-z0-9])benchmark(?:s|ing)?(?![a-z0-9])")
_TITLE = re.compile(rb"(?m)^ {0,3}#[ \t]+([^\r\n]+)")


def _graph(docs):
    links = tuple(outgoing for _, _, outgoing in docs)
    if sum(map(len, links)) <= _MAX_EDGES:
        return links

    # Grant one distinct nonself destination per page per turn.
    active = deque((i, iter(row)) for i, row in enumerate(links) if row)
    kept = tuple({} for _ in links)
    remaining = _MAX_EDGES
    while active and remaining:
        i, outgoing = active.popleft()
        for target in outgoing:
            if target != i and target not in kept[i]:
                kept[i][target] = None
                remaining -= 1
                active.append((i, outgoing))
                break
    return tuple(tuple(destinations) for destinations in kept)


def _name(text):
    return re.sub(r"[-_\s]+", " ", text.casefold()).strip()


def _sample(ids, limit):
    if len(ids) <= limit:
        return tuple(ids)
    if limit == 1:
        return (ids[0],)
    return tuple(ids[i * (len(ids) - 1) // (limit - 1)] for i in range(limit))


def build(docs):
    """Keep page IDs and ask about distinct entry and benchmark page pairs."""
    graph = _graph(docs)
    entrances = []
    benchmarks = []
    for i, (path, content, _) in enumerate(docs):
        stem = path.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        match = _TITLE.search(content, 0, 4096)
        title = match[1].decode("utf-8", "ignore").strip(" \t#") if match else ""
        if _name(stem) in _ENTRIES or _name(title) in _ENTRIES:
            breadth = len(set(graph[i]) - {i})
            entrances.append((path.count("/"), -breadth, i))
        if _BENCHMARK.search(path.casefold()) or _BENCHMARK.search(title.casefold()):
            benchmarks.append(i)

    if not entrances or not benchmarks:
        return graph, ()

    # Compare the same destinations across entrances. Spend spare columns on
    # more entrances when there are very few benchmark pages.
    source_limit = max(16, _MAX_PAIRS // len(benchmarks))
    sources = tuple(i for _, _, i in sorted(entrances)[:source_limit])
    targets = _sample(benchmarks, _MAX_PAIRS // len(sources))
    requests = tuple((s, t) for s in sources for t in targets if s != t)
    return graph, requests
