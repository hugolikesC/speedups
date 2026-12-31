"""Dialogue reachability checks for a detective game's script editor."""

from random import Random


def _interview(graph, n, rng):
    first = len(graph)
    early_exits = []
    # Reserve one vertex for the witness's closing line.
    for _ in range(rng.randrange(2, 7)):
        menu = len(graph)
        if menu == n - 1:
            break
        graph.append(())
        questions = []
        for _ in range(rng.randrange(1, 5)):
            start = len(graph)
            if start == n - 1:
                break
            questions.append(start)
            stop = min(start + rng.randrange(1, 4), n - 1)
            graph.extend((i + 1,) for i in range(start, stop - 1))
            if rng.randrange(5) == 0:
                early_exits.append(stop - 1)
                graph.append(())
            else:
                graph.append((menu,))
        # The last option moves on to the next topic or the closing line.
        graph[menu] = (*questions, len(graph))

    goodbye = len(graph)
    graph.append(())
    for line in early_exits:
        graph[line] = (goodbye,)
    return first, goodbye


def generate(seed, n, q):
    """Return a graph of independent interviews and ordered pairs of lines."""
    if n < 1 or q < 0:
        raise ValueError("Expected n >= 1 and q >= 0")
    rng = Random(seed)
    graph = []
    interviews = []
    while len(graph) < n:
        interviews.append(_interview(graph, n, rng))

    requests = []
    while len(requests) < q:
        first, last = interviews[rng.randrange(len(interviews))]
        focus = rng.randrange(first, last + 1)
        # Check possible predecessors and continuations of one edited line.
        for _ in range(min(rng.randrange(2, 7), q - len(requests))):
            if first == last:
                other = focus
            else:
                other = rng.randrange(first, last)
                if other >= focus:
                    other += 1
            pair = (focus, other) if rng.randrange(2) else (other, focus)
            requests.append(pair)
    return tuple(graph), tuple(requests)
