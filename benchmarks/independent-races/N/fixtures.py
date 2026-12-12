"""Can a pipeline place all stages in two alternating banks?

Every directed link requires different banks at its endpoints. The input
is an immutable table of outgoing links. Every stage is reachable from 0.
"""

from collections import deque
from functools import partial
from random import Random

BLOCK = 64


def _direct(graph):
    """Ordinary breadth-first coloring with one color per frontier."""
    if not graph:
        return True
    colors = [None] * len(graph)
    colors[0] = own = False
    frontier = [0]
    while frontier:
        following = []
        push = following.append
        other = not own
        for u in frontier:
            for v in graph[u]:
                mark = colors[v]
                if mark is None:
                    colors[v] = other
                    push(v)
                elif mark is own:
                    return False
        frontier = following
        own = other
    return True


def _walk(graph, fifo):
    """Use the same worklist loop for both orders. Mark on insertion."""
    n = len(graph)
    if not n:
        return True
    colors = bytearray(n)  # at most 30,174 bytes here
    colors[0] = 1
    pending = deque([0])
    push = pending.append
    pop = pending.popleft if fifo else pending.pop
    # Reachability guarantees n removals unless an edge fails first.
    for start in range(0, n, BLOCK):
        for _ in range(min(BLOCK, n - start)):
            u = pop()
            own = colors[u]
            for v in graph[u]:  # at most three outgoing links
                mark = colors[v]
                if not mark:
                    colors[v] = 3 - own
                    push(v)
                elif mark == own:
                    return False
        if start + BLOCK < n:
            yield None
    return True


def _graphs(seed):
    """Build the input tables before any request. No colors are stored."""
    draw = Random(seed).random
    links = [[]]

    def stage():
        links.append([])
        return len(links) - 1

    def connect(u, v):
        # Each processing run has an odd number of links, from 9 to 15.
        for _ in range(8 + 2 * int(draw() * 4)):
            x = stage()
            links[u].append(x)
            u = x
        links[u].append(v)

    # Nine binary splits and nine merges. Two early feeds come from
    # different halves of the splitter. A later check uses the final output.
    layer = [0]
    for depth in range(1, 19):
        width = 1 << min(depth, 18 - depth)
        dest = [stage() for _ in range(width)]
        if width > len(layer):
            for i, v in enumerate(dest):
                connect(layer[i // 2], v)
        else:
            for i, u in enumerate(layer):
                connect(u, dest[i // 2])
        layer = dest
        if depth == 4:
            early = layer[int(draw() * 8)], layer[8 + int(draw() * 8)]

    # Each check joins three paths of length four. Swapping two outgoing
    # links changes the lengths to three, five and four, preserving degrees.
    swaps = []
    for first, second in (early, (layer[0], layer[0])):
        left, right, join = stage(), stage(), stage()
        links[first].append(left)
        links[second].append(right)
        paths = []
        for source in (left, left, right):
            a, b, c = stage(), stage(), stage()
            links[source].append(a)
            links[a].append(b)
            links[b].append(c)
            links[c].append(join)
            paths.append((a, b, c))
        swaps.append((paths[0][0], paths[1][1]))

    labels = [0] + sorted(range(1, len(links)), key=lambda _: draw())
    rows = [None] * len(links)
    for u, targets in enumerate(links):
        rows[labels[u]] = tuple(sorted(labels[v] for v in targets))
    for change in (*swaps, None):
        graph = rows.copy()
        if change is not None:
            a, b = (labels[x] for x in change)
            graph[a], graph[b] = graph[b], graph[a]
        yield tuple(graph)


def cases(seed):
    names = ("n-bank-a", "n-bank-b", "n-bank-c")
    for name, graph in zip(names, _graphs(seed), strict=True):
        yield name, partial(_direct, graph), {
            "queue": partial(_walk, graph, True),
            "stack": partial(_walk, graph, False),
        }
