"""Run alone, or pass a directory containing the change-schedule experiment."""

from collections import Counter, namedtuple
from itertools import product, repeat
import sys


Graph = namedtuple("Graph", "initial stages")


def direct(graph, observe, requests):
    values = list(graph.initial)
    rows = []
    for patch in requests:
        for slot, value in patch.items():
            values[slot] = value
        current = values.copy()
        for fn, parents in graph.stages:
            current.append(fn(*(current[p] for p in parents)))
        rows.append(tuple(current[p] for p in observe))
    return rows


def changes(columns, parents, end, work):
    """Merge actual change times, grouping simultaneous changes before use."""
    series = [columns[p] for p in parents]
    pos = [0] * len(series)
    args = [None] * len(series)
    work["streams"] += len(series)
    t = 0
    while t < end:
        next_time = end
        work["cursor_checks"] += len(series)
        for i, events in enumerate(series):
            k = pos[i]
            if k < len(events) and events[k][0] == t:
                args[i] = events[k][1]
                k += 1
                pos[i] = k
                work["advances"] += 1
            if k < len(events) and events[k][0] < next_time:
                next_time = events[k][0]
        yield t, tuple(args)
        t = next_time


def runs(graph, observe, requests, local=False):
    """Independent sparse baseline. One callback per changed local binding."""
    n = len(requests)
    work = Counter(request_reads=n, output_refs=n)
    if not n:
        return [], work
    columns = [[(0, value)] for value in graph.initial]
    for t, patch in enumerate(requests):
        for i, value in patch.items():
            work["patch_items"] += 1
            events = columns[i]
            if t == 0:
                events[0] = (0, value)
            else:
                work["source_tests"] += 1
                if events[-1][1] != value:
                    events.append((t, value))
    for fn, parents in graph.stages:
        result = []
        if local:
            before = work["extra_cells"]
            fn = _memo(fn, work)
        for t, args in changes(columns, parents, n, work):
            work["arg_reads"] += len(args)
            work["calls"] += 1
            value = fn(*args)
            if result:
                work["cutoff_tests"] += 1
                if value == result[-1][1]:
                    continue
            result.append((t, value))
        columns.append(result)
        if local:
            work["peak_stage_cells"] = max(work["peak_stage_cells"], work["extra_cells"] - before)
    if local:
        work["dispatches"] = work["calls"]
        work["calls"] -= work["shared_hits"]
    work["run_pairs"] = sum(map(len, columns))
    rows = []
    for t, row in changes(columns, observe, n, work):
        work["output_fields"] += len(row)
        if t:
            rows.extend(repeat(rows[-1], t - len(rows)))
        rows.append(row)
    rows.extend(repeat(rows[-1], n - len(rows)))
    return rows, work


def _memo(fn, work):
    cache = {}

    def apply(*args):
        work["extra_probes"] += 1
        work["extra_key_fields"] += len(args)
        if (value := cache.get(args, cache)) is cache:
            value = cache[args] = fn(*args)
            work["extra_writes"] += 1
            work["extra_cells"] += len(args) + 1
        else:
            work["shared_hits"] += 1
        return value

    return apply


def pooled(run, graph, observe, requests, *, separate_constants=True):
    """Share identical callbacks across sites for this queue only."""
    c = Counter()
    touched = set()
    if separate_constants:
        for patch in requests:
            touched.update(patch)
            c["extra_requests"] += 1
            c["extra_patch_items"] += len(patch)
    signatures = []
    for fn, parents in graph.stages:
        fixed = ()
        if separate_constants:
            c["signature_edges"] += len(parents)
            fixed = tuple((i, graph.initial[p]) for i, p in enumerate(parents)
                          if p < len(graph.initial) and p not in touched)
            c["fixed_pairs"] += len(fixed)
        signatures.append((id(fn), len(parents), fixed))
    c["signatures"] = len(signatures)
    frequency = Counter(signatures)
    shared, stages = {}, []
    for (fn, parents), key in zip(graph.stages, signatures):
        if frequency[key] > 1:
            if key not in shared:
                shared[key] = _memo(fn, c)
            fn = shared[key]
        stages.append((fn, parents))
    c["groups"] = len(shared)
    rows, raw = run(Graph(graph.initial, stages), observe, requests)
    c.update(raw)
    c["dispatches"] = c["calls"]
    c["calls"] -= c["shared_hits"]
    return rows, c


# Model a departure board with several walking times to the same stop.
def ready(now, walk):
    return now + walk


def services(minute):
    return tuple((minute + period - 1) // period * period for period in (7, 11, 13, 17))


def choose(minute, options):
    return min((t - minute, route, t) for route, t in enumerate(options))


def display(choice):
    wait, route, t = choice
    return f"Line {route + 1} at {t // 60:02}:{t % 60:02} (+{wait})"


def departures(n=24, ticks=96):
    initial = (480, *range(n))
    stages, displays = [], []
    for i in range(n):
        a = len(initial) + len(stages)
        stages.extend([(ready, (0, i + 1)), (services, (a,)),
                       (choose, (a, a + 1)), (display, (a + 2,))])
        displays.append(a + 3)
    return Graph(initial, stages), (0, *displays, displays[0]), [{0: 480 + i} for i in range(ticks)]


def board_control(case):
    """Cache the complete three-step panel under its readiness minute."""
    graph, observe, requests = case
    values = list(graph.initial)
    rows, saved = [], {}
    work = Counter(request_reads=len(requests), output_refs=len(requests))
    for patch in requests:
        for i, value in patch.items():
            values[i] = value
            work["patch_items"] += 1
        board = [values[0]]
        for i in range(1, len(values)):
            minute = ready(values[0], values[i])
            work["calls"] += 1
            work["arg_reads"] += 2
            work["extra_probes"] += 1
            work["extra_key_fields"] += 1
            entry = saved.get(minute)
            if entry is None:
                saved[minute] = entry = display(choose(minute, services(minute)))
                work["calls"] += 3
                work["arg_reads"] += 4
                work["extra_cells"] += 2
                work["extra_writes"] += 1
            else:
                work["shared_hits"] += 1
            board.append(entry)
        board.append(board[1])
        rows.append(tuple(board))
        work["output_fields"] += len(observe)
    return rows, work


def combined(a, b):
    return a + b


def label(total):
    return f"{total:,}"


def meters(n=24):
    """Disjoint increasing counter pairs. Exactly one source changes per tick."""
    initial = tuple(x for i in range(n) for x in (1000 * i, 0))
    stages, observe = [], []
    for i in range(n):
        a = len(initial) + len(stages)
        stages.extend([(combined, (2 * i, 2 * i + 1)), (label, (a,))])
        observe.append(a + 1)
    updates = [{}] + [{j: initial[j] + amount} for amount in (1, 2, 3)
                      for j in range(len(initial))]
    return Graph(initial, stages), tuple(observe), updates


def setting(site, power, night):
    return 4 * site + 2 * power + night


def indicators(n=24):
    """A unique sequence number and two common switches controlling all sites."""
    initial = (0, 0, 0, *range(n))
    stages, observe = [], [0]
    for i in range(n):
        a = len(initial) + len(stages)
        stages.extend([(setting, (i + 3, 1, 2)), (label, (a,))])
        observe.append(a + 1)
    updates = [{0: t, 1: t % 2, 2: (t // 2) % 2} for t in range(128)]
    return Graph(initial, stages), tuple(observe), updates


def execute(case, target, board=False):
    graph, observe, requests = case
    before = [patch.copy() for patch in requests]
    expected = direct(*case)
    records = {"runs": runs(*case), "runs+local": runs(*case, local=True),
               "runs+pool": pooled(runs, *case)}
    if board:
        records["fused"] = board_control(case)
    if target:
        for mode in ("direct", "dirty", "memo", "replan", "batch", "auto"):
            records[mode] = target(*case, mode)
        records["batch+raw"] = pooled(target, *case, separate_constants=False)
        records["batch+pool"] = pooled(target, *case)
    for name, (rows, counts) in records.items():
        if rows != expected or any(type(row) is not tuple for row in rows):
            raise AssertionError((name, "ordered replies"))
        if counts["output_refs"] != len(expected) or requests != before:
            raise AssertionError((name, "input or output count"))
    # A new cold run over the same graph cannot overwrite any saved answers.
    other = list(reversed(requests))
    answer = direct(graph, observe, other)
    for run in ([runs, target] if target else [runs]):
        if pooled(run, graph, observe, other)[0] != answer:
            raise AssertionError("reversed queue")
    if any(rows != expected for rows, _ in records.values()):
        raise AssertionError("saved replies")
    return {name: counts for name, (_, counts) in records.items()}


def edge_checks(target):
    # Distinct unhashable callables which compare equal must never share.
    class Op:
        __hash__ = None

        def __init__(self, factor):
            self.factor = factor

        def __eq__(self, other):
            return True

        def __call__(self, x, y):
            return self.factor * x - y

    a, b = Op(3), Op(7)
    graph = Graph((0, 0), [(a, (0, 1)), (b, (0, 1)), (a, (1, 0)),
                           (a, (0, 0)), (lambda: None, ())])
    edits = [{0: 2, 1: 3}, {}, {0: 3, 1: 2}, {0: 0, 1: 0}, {}, {1: 2}]
    for observe in ((4, 2, 1, 4, 6, 5, 3), ()):
        for queue in (edits, [], [{}], [{}] * 10):
            execute((graph, observe, queue), target)
    for sample in product(({}, {0: 1}, {1: 1}, {0: 1, 1: 0}), repeat=3):
        execute((graph, (2, 3, 4, 6, 0, 1, 2), list(sample)), target)
    execute((Graph((), []), (), [{}, {}, {}]), target)

    for n, ticks in ((1, 7), (4, 1), (8, 19)):
        case = departures(n, ticks)
        metrics = execute(case, target, board=True)
        for mode in ("runs+pool", "fused", "batch+pool"):
            if mode in metrics and metrics[mode]["calls"] != n * ticks + 3 * (n + ticks - 1):
                raise AssertionError((mode, n, ticks))
    graph, observe, queue = case
    separate = Graph(graph.initial, [(lambda *x, f=fn: f(*x), parents)
                                    for fn, parents in graph.stages])
    counts = execute((separate, observe, queue), target)["runs+pool"]
    if counts["groups"] or counts["shared_hits"]:
        raise AssertionError("separate function objects")


def main(target=None, detail=False):
    edge_checks(target)
    names = ("calls", "arg_reads", "output_fields", "joint_key_cells",
             "cursor_checks", "extra_probes", "shared_hits", "extra_cells")
    print("case method", *names)
    for name, case in (("departures", departures()), ("meters", meters()),
                       ("indicators", indicators())):
        for mode, c in execute(case, target, board=name == "departures").items():
            print(name, mode, *(c[k] for k in names))
            if detail:
                print(dict(sorted(c.items())))
    print("Ordered and saved answers passed.")


if __name__ == "__main__":
    paths = [arg for arg in sys.argv[1:] if arg != "--detail"]
    if paths:
        sys.path.insert(0, paths[0])
        from experiment import run
    else:
        run = None
    main(run, "--detail" in sys.argv)
