"""Reachability from course launchers to their assigned exercises."""


def example(n):
    """Return a course manual, exercise pages and two-hop launcher requests."""
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("expected an integer from 1 through 4096")
    exercises = min(n, 1023)
    # The manual continues through the exercises and ends with a closing page.
    end = n + exercises + 1
    graph = [tuple(range(i + 1, min(i + 5, end))) for i in range(end)]
    requests = [(0, 1)]
    for i in range(exercises):
        launcher = len(graph)
        target = n + i
        graph.append((launcher + 1,))
        # The briefing links to the exercise and back to the course start.
        graph.append((target, 0))
        requests.append((launcher, target))
    return tuple(graph), tuple(requests)
