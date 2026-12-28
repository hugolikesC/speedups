"""Check ordered answers and count edge reads on a family of stable routes."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations_with_replacement, product
import sys


STOP = 1 << 256
TOP = STOP - 1


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference_route(graph, limit):
    # Compute distances to the goal without a discovery queue. Among shortest
    # paths choose the earliest outgoing edge preserving the remaining length.
    n = len(graph)
    distance = [n] * n
    distance[-1] = 0
    for _ in range(n - 1):
        changed = False
        for v in range(n - 2, -1, -1):
            for u, fee in graph[v]:
                if fee <= limit and distance[u] + 1 < distance[v]:
                    distance[v] = distance[u] + 1
                    changed = True
        if not changed:
            break
    if distance[0] == n:
        return ()
    path = [0]
    while path[-1] != n - 1:
        v = path[-1]
        path.append(next(u for u, fee in graph[v]
                         if fee <= limit and distance[u] + 1 == distance[v]))
    return tuple(path)


def reference(job):
    op, data, queries = job

    def one(x):
        if op == "route":
            return reference_route(data, x)
        if op == "asof":
            return sum(t <= x for t in data)
        result = []
        if op == "wrap":
            start = 0
            while start < len(data):
                end = start + 1
                while end < len(data) and sum(data[start:end + 1]) <= x:
                    end += 1
                result.append(end)
                start = end
        elif op == "sensor":
            for i, value in enumerate(data):
                if not result or abs(value - data[result[-1]]) > x:
                    result.append(i)
        else:
            raise ValueError(op)
        return tuple(result)

    return tuple(one(x) for x in queries)


def check_reply(label, value, expected):
    if type(value) is not tuple or len(value) != len(expected):
        raise AssertionError((label, "outer type or length", value, expected))
    for i, (a, b) in enumerate(zip(value, expected)):
        if (type(a) is not type(b) or a != b or
                (type(b) is tuple and any(type(x) is not int for x in a))):
            raise AssertionError((label, i, a, b))


def require_exit(graph):
    # A feasible path entering any nonterminal must also leave it.
    need = [min((fee for _, fee in row), default=STOP) for row in graph]
    need[-1] = 0
    return tuple(tuple((u, max(fee, need[u])) for u, fee in row)
                 for row in graph)


def corridor(m, prefix, returns=False):
    # Each newly admitted branch has an expensive last hop. The final branch
    # is always usable. When the expensive hops open, the first branch wins.
    fallback = prefix + m + 1
    goal = fallback + 1
    graph = [((i + 1, 0),) for i in range(prefix)]
    graph.append(tuple((prefix + j, j) for j in range(1, m + 1))
                 + ((fallback, 0),))
    branch = (((0, 0),) if returns else ()) + ((goal, m + 1),)
    graph.extend([branch] * m)
    graph.extend([((goal, 0),), ()])
    return tuple(graph)


def small_jobs():
    limits = (0, 1, 0, TOP, 2, 1)
    arcs = tuple(product(range(3), range(2)))
    rows = [r for n in range(3) for r in product(arcs, repeat=n)]
    for first, second in product(rows, repeat=2):
        yield "route", (first, second, ()), limits
    # Choices between equal-length paths, ordered parallel arcs and cycles.
    for a, b, c, d in product(range(3), repeat=4):
        first = ((1, a), (2, b), (1, 0))
        for row in (first, first[::-1]):
            graph = (row, ((2, 0), (3, c)), ((1, 0), (3, d)), ())
            yield "route", graph, (1, 0, 2, 1, 0, TOP)
    yield "route", ((),), limits
    yield "route", ((), ()), ()
    yield "route", (((1, TOP), (2, STOP)), ((2, 0),), ()), limits

    zigzag = (0, 3, 1, 5, 2, 6, 4, TOP, 0, 2, 1)
    for n in range(5):
        for tokens in product((1, 2, 4), repeat=n):
            yield "wrap", tokens, zigzag
        for readings in product((-2, 0, 1, 4), repeat=n):
            yield "sensor", readings, zigzag
        for stamps in combinations_with_replacement((0, 1, 5, TOP, STOP), n):
            yield "asof", stamps, zigzag
    for op, data in (("sensor", (-STOP, 0, TOP, 2 * STOP, 0)),
                     ("wrap", (TOP, 1, STOP, 2, 3)),
                     ("asof", (STOP, STOP + 1))):
        yield op, data, ()
        yield op, data, (TOP, TOP - 1, 4, 5, 0, TOP)
    # Learn enough distinct answers to merge several directory runs. Then
    # query previously learned values in different orders.
    sweep = tuple(range(132))
    mixed = sweep[::2] + sweep[1::2] + sweep[::-1] + sweep[::3]
    yield "sensor", sweep, mixed
    yield "wrap", (1,) * len(sweep), mixed
    yield "route", corridor(128, 4), mixed


def watched(graph, reads):
    # These tuple subclasses are used only for a separate diagnostic replay.
    class Row(tuple):
        def __iter__(self):
            for edge in super().__iter__():
                reads[0] += 1
                yield edge

        def __getitem__(self, i):
            item = super().__getitem__(i)
            reads[0] += len(item) if isinstance(i, slice) else 1
            return item

    return tuple(Row(row) for row in graph)


def measure(name, job, direct, improved, expected):
    _, graph, queries = job
    for label, solve, prepare in (("direct", direct, False),
                                  ("rollback", improved, False),
                                  ("exit", improved, True)):
        reads = [0]
        data = watched(graph, reads)
        if prepare:
            data = watched(require_exit(data), reads)
        setup = reads[0]
        reply = solve(("route", data, queries))
        check_reply((name, label, "diagnostic"), reply, expected)
        distinct = []
        for answer in reply:
            if not any(answer is saved for saved in distinct):
                distinct.append(answer)
        print(name, label, "setup", setup, "search", reads[0] - setup,
              "total", reads[0], "distinct path tuples", len(distinct),
              "retained path entries", sum(map(len, distinct)))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: audit.py trial.py improved.py")
    direct = load("original", sys.argv[1]).direct
    improved = load("proposal", sys.argv[2]).improved
    saved = []
    count = 0

    def verify(job, keep=False):
        nonlocal count
        expected = reference(job)
        op, data, queries = job
        replies = [("direct", direct(job)), ("rollback", improved(job))]
        if op == "route":
            lifted = require_exit(data)
            replies.append(("exit", improved((op, lifted, queries))))
        for label, value in replies:
            check_reply((count, label, job), value, expected)
            if keep:
                saved.append((label, value, expected))
        count += 1
        return expected

    for job in small_jobs():
        verify(job, len(job[2]) > 100 or count % 137 == 0)
    m = 128
    for name, graph, queries in (
        ("increasing", corridor(m, m), tuple(range(m + 2))),
        ("return-arcs", corridor(m, m, True), tuple(range(m + 2))),
        ("one-query", corridor(m, m), (0,)),
    ):
        job = ("route", graph, queries)
        expected = verify(job, True)
        measure(name, job, direct, improved, expected)

    for label, value, expected in saved:
        check_reply(("retained", label), value, expected)
    print("passed", count, "jobs and", len(saved), "retained replies")


if __name__ == "__main__":
    main()
