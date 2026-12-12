"""A small, deterministic shuttle dashboard with exact route reuse."""

import argparse
import json
from contextlib import nullcontext
from hashlib import sha256
from heapq import heappop, heappush
from itertools import product
from random import Random
from statistics import median
from time import perf_counter_ns as clock

if __package__:
    from .replay import Node, Session, Store
else:
    from replay import Node, Session, Store

N = 64
ORIGINS = (0, 4, 7, 16, 19, 23, 32, 36, 39, 56, 59, 63)
METHODS = ("full", "memo", "labels", "pilot", "hybrid", "replay")
WORKLOADS = ("mixed", "polling", "rewrites")
INF = N * 256


def inputs(profile):
    """Directed 8 by 8 grid with optional diagonal services and transfer waits."""
    if profile not in WORKLOADS:
        raise ValueError("unknown workload")
    draw = Random(2791).random
    edges, slow = [], set()
    for u in range(N):
        for step in (1, 8, 9):
            if u + step >= N or (step != 8 and u % 8 == 7):
                continue
            if step == 9 and u % 4 != 1:
                slow.update((len(edges), len(edges) + 1))
            edges.extend(((u, u + step), (u + step, u)))

    def schedule():
        return bytes(13 + int(8 * draw()) if i in slow else 2 + int(5 * draw())
                     for i in range(len(edges)))

    base = schedule()
    events = [("cold", {}, 18)]
    if profile == "rewrites":
        for i in range(6):
            events.append((f"refresh-{i + 1}", dict(enumerate(schedule())), 18))
    else:
        a, b, c = (edges.index(e) for e in ((0, 9), (18, 19), (36, 28)))
        events.extend([
            ("repeat", {}, 18), ("limit", {}, 12),
            ("delay", {a: base[a] + 1}, 12), ("express", {a: 1}, 12),
            ("closure", {a: 0}, 12),
            ("reroute", {a: base[a], b: 1, c: base[c] + 6}, 20),
            ("undo", {b: base[b], c: base[c]}, 18),
            ("transfers", {i: base[i] + 1 for i in slow}, 18),
            ("mixed", {i: 1 if i == a else base[i] for i in slow}, 18),
            ("replace", dict(enumerate(schedule())), 18),
            ("follow-up", {a: 1}, 18), ("restore", dict(enumerate(base)), 18),
        ])
        if profile == "polling":
            events = [item for event in events
                      for item in (event, (event[0] + "-poll", {}, event[2]))]
    return tuple(edges), base, events


def index(edges, reverse=False):
    links = [[] for _ in range(N)]
    for i, (u, v) in enumerate(edges):
        if reverse:
            u, v = v, u
        links[u].append((v, i))
    return links


def distances(links, weights, origin):
    d = [INF] * N
    d[origin] = 0
    queue = [(0, origin)]
    while queue:
        t, u = heappop(queue)
        if t != d[u]:
            continue
        for v, i in links[u]:
            w = weights[i]
            if w and t + w < d[v]:
                d[v] = t + w
                heappush(queue, (t + w, v))
    if INF in d:
        raise ValueError("unreachable stop")
    return d


def metrics(d, limit):
    return [sum(t <= limit for t in d) - 1, sum(d), max(d)]


def valid(d, old, new, patch, edges, incoming):
    """Test if d is still a shortest-distance row after the entire patch."""
    for i in patch:
        if old[i] == new[i]:
            continue
        u, v = edges[i]
        if new[i] and d[u] + new[i] < d[v]:
            return False
        if old[i] and d[u] + old[i] == d[v]:
            if not any(new[j] and d[p] + new[j] == d[v] for p, j in incoming[v]):
                return False
    return True


class Dashboard:
    def update(self, patch, limit):
        """Send link-index replacements and the current nonnegative cutoff."""
        a = clock()
        if type(patch) is not dict or type(limit) is not int or limit < 0:
            raise ValueError("expected a patch dictionary and integer cutoff")
        w = self.weights
        if patch:
            changes = bytearray(w)
            for i, value in patch.items():
                if type(i) is not int or i < 0 or type(value) is not int:
                    raise ValueError("expected integer link indices and minutes")
                changes[i] = value
            w = bytes(changes)
        self.edit_ns = clock() - a
        result, self.calls, self.action = self._solve(w, limit, patch)
        self.weights, self.limit = w, limit
        return result


class Local(Dashboard):
    def __init__(self, mode, edges, base):
        if mode not in METHODS or mode == "replay":
            raise ValueError("unknown local method")
        self.mode, self.edges, self.links = mode, edges, index(edges)
        self.incoming = index(edges, True) if mode in ("labels", "pilot", "hybrid") else None
        self.history = mode in ("memo", "hybrid")
        self.saved, self.reports = {}, {}
        self.weights, self.limit, self.rows, self.board = base, None, None, None

    def _solve(self, w, limit, patch):
        if self.mode == "full":
            self.rows = [distances(self.links, w, s) for s in ORIGINS]
            return [metrics(d, limit) for d in self.rows], len(ORIGINS), "rebuild"
        rows, calls, action = None, 0, "rebuild"
        if self.history and w in self.saved:
            rows, action = self.saved[w], "hit"
        elif self.incoming is not None and self.rows is not None:
            if w == self.weights:
                rows, action = self.rows, "same"
            else:
                # Negative control. A failed first origin can be unrepresentative.
                pilot = self.mode == "pilot" and len(patch) >= N
                rows, action = [], "verify"
                for origin, d in zip(ORIGINS, self.rows):
                    if valid(d, self.weights, w, patch, self.edges, self.incoming):
                        rows.append(d)
                    elif pilot and not rows:
                        rows, action = None, "fallback"
                        break
                    else:
                        rows.append(distances(self.links, w, origin))
                        calls += 1
        if rows is None:
            rows = [distances(self.links, w, s) for s in ORIGINS]
            calls = len(rows)
        board = self.reports.get((w, limit)) if self.history else None
        if board is None:
            board = [self.board[i] if limit == self.limit and self.rows[i] is d
                     else metrics(d, limit) for i, d in enumerate(rows)]
        if self.history:
            self.saved[w] = rows
            self.reports[w, limit] = board
        self.rows, self.board = rows, board
        return [r.copy() for r in board], calls, action

    def inspect(self):
        return [row.copy() for row in self.rows]

    def size(self):
        if self.history:
            return {"maps": len(self.saved), "reports": len(self.reports),
                    "rows": len({id(d) for matrix in self.saved.values() for d in matrix})}
        return {"reusable_rows": 0 if self.mode == "full" else len(ORIGINS)}


def sources(w, limit):
    return [Node("map", "map", "1", w), Node("cut", "cut", "1", {"t": limit})]


class Replay(Dashboard):
    def __init__(self, db, edges, base):
        links = index(edges)
        handlers = {
            "map": lambda p, x: p,
            "cut": lambda p, x: p["t"],
            "route": lambda p, x: distances(links, x["w"], p["origin"]),
            "metrics": lambda p, x: metrics(x["d"], x["t"]),
            "board": lambda p, x: [x[k] for k in sorted(x)],
        }
        self.keys = [f"{i:02d}" for i in range(len(ORIGINS))]
        self.weights, self.limit = base, 18
        nodes = sources(base, self.limit)
        for key, s in zip(self.keys, ORIGINS):
            nodes.append(Node("d" + key, "route", "1", {"origin": s}, {"w": "map"}))
            nodes.append(Node("m" + key, "metrics", "1", {}, {"d": "d" + key, "t": "cut"}))
        nodes.append(Node("out", "board", "1", {}, {k: "m" + k for k in self.keys}))
        scope = "shuttle-v1-" + sha256(bytes(x for edge in edges for x in edge)).hexdigest()
        self.live = Session(nodes, handlers, db, namespace=scope)
        self.db = db

    def _solve(self, w, limit, patch):
        changed = []
        if w != self.weights:
            changed.append(Node("map", "map", "1", w))
        if limit != self.limit:
            changed.append(Node("cut", "cut", "1", {"t": limit}))
        step = self.live.apply(changed, mode="update")
        calls = sum(k.startswith("d") for k in step.executed)
        return self.live.output("out"), calls, [len(step.visited), len(step.executed), len(step.hits)]

    def inspect(self):
        snapshot = self.live.outputs()
        return [snapshot["d" + k] for k in self.keys]

    def size(self):
        return self.db.stats()


def reference(profile):
    """Independent all-pairs shortest paths with list-based schedule updates."""
    edges, w, events = inputs(profile)
    history, last = {}, []
    for name, patch, limit in events:
        w = bytes(patch.get(i, value) for i, value in enumerate(w))
        fresh = w not in history
        if fresh:
            cost = [[INF] * N for _ in range(N)]
            for i in range(N):
                cost[i][i] = 0
            for (u, v), t in zip(edges, w):
                if t:
                    cost[u][v] = t
            for k, via in enumerate(cost):
                for row in cost:
                    a = row[k]
                    if a < INF:
                        for j, b in enumerate(via):
                            if a + b < row[j]:
                                row[j] = a + b
            history[w] = [cost[s] for s in ORIGINS]
        rows = history[w]
        out = [[len([t for t in row if 0 < t <= limit]), sum(row), max(row)] for row in rows]
        diff = sum(a != b for a, b in zip(rows, last)) if last else len(rows)
        fallback = bool(last and len(patch) >= N and rows[0] != last[0])
        yield name, rows, out, diff, len(rows) if fresh else 0, fallback
        last = rows


def trial(mode, profile, expected):
    start = clock()
    edges, w, events = inputs(profile)
    loaded = clock()
    trace = []
    with (Store(":memory:") if mode == "replay" else nullcontext()) as db:
        solver = Replay(db, edges, w) if db else Local(mode, edges, w)
        planned = clock()
        for (name, patch, limit), oracle in zip(events, expected, strict=True):
            tag, rows, board, diff, misses, fallback = oracle
            a = clock()
            result = solver.update(patch, limit)
            elapsed = clock() - a
            calls, action = solver.calls, solver.action
            rebuild = mode == "pilot" and fallback
            need = {"full": len(rows), "memo": misses, "replay": misses, "labels": diff,
                    "pilot": len(rows) if rebuild else diff, "hybrid": diff if misses else 0}
            actual = solver.inspect()
            if tag != name or result != board or actual != rows or calls != need[mode]:
                raise AssertionError((mode, name, calls, need[mode]))
            if any(type(x) is not int for row in actual + result for x in row):
                raise AssertionError("non-integer result")
            if (action == "fallback") != rebuild:
                raise AssertionError("unexpected pilot decision")
            if mode == "replay" and action[0] != action[1] + action[2]:
                raise AssertionError("inconsistent visit counts")
            trace.append([name, len(patch), solver.edit_ns, elapsed - solver.edit_ns, calls, action])
        size = solver.size()
        done = clock()
        del solver
    closed = clock()
    return {"input": loaded - start, "setup": planned - loaded, "trace": trace,
            "retained": size, "close": closed - done}


def columns(sample):
    times = [r[2] + r[3] for r in sample["trace"]]
    edits = sum(r[2] for r in sample["trace"])
    cold = sample["setup"] + times[0]
    warm = sum(times[1:])
    total = sample["input"] + cold + warm + sample["close"]
    return [sample["input"], sample["setup"], edits, cold, times[1], warm, sample["close"], total]


def checks():
    """Exhaust all old/new three-stop pairs with small integer link times."""
    edges = [(u, v) for u in range(3) for v in range(3) if u != v]
    incoming = index(edges, True)
    maps = []
    for w in product(range(3), repeat=6):
        arc = {e: t or INF for e, t in zip(edges, w)}
        lengths = [min(arc[u, v], arc[u, 3 - u - v] + arc[3 - u - v, v]) for u, v in edges]
        if max(lengths) < INF:
            maps.append((w, (0, lengths[0], lengths[1])))  # First two arcs leave 0.
    if len(maps) != 416:
        raise AssertionError("unexpected number of connected maps")
    for old, d in maps:
        for new, target in maps:
            if valid(d, old, new, range(6), edges, incoming) != (d == target):
                raise AssertionError((old, new, d, target))

    edges, w, events = inputs("mixed")
    blocked = {i: 0 for i, (u, _) in enumerate(edges) if u == 0}
    for mode in METHODS:
        with (Store(":memory:") if mode == "replay" else nullcontext()) as db:
            solver = Replay(db, edges, w) if db else Local(mode, edges, w)
            initial = solver.update({}, 18)
            solver.update({}, 18)[0][0] = -1
            try:
                solver.update(blocked, 15)
            except ValueError:
                pass
            else:
                raise AssertionError("unreachable stops accepted")
            if solver.update({}, 18) != initial or initial[0][0] < 0:
                raise AssertionError("stale state or leaked mutable answer")

    transfers = next(p for tag, p, _ in events if tag == "transfers")
    for arc, calls in [((0, 9), 12), ((63, 54), 1)]:
        pilot = Local("pilot", edges, w)
        pilot.update(transfers, 18)
        target = edges.index(arc)
        pilot.update({i: 1 if i == target else w[i] for i in transfers}, 18)
        if pilot.calls != calls:
            raise AssertionError("expected origin-sensitive fallback")


def benchmark(trials):
    rng = Random(311)
    data = {}
    for name in WORKLOADS:
        expected = list(reference(name))
        group = data[name] = {m: [] for m in METHODS}
        for _ in range(trials):
            for m in rng.sample(METHODS, len(METHODS)):
                group[m].append(trial(m, name, expected))
    return data


def display(data):
    for name, group in data.items():
        checked = sum(len(s["trace"]) for samples in group.values() for s in samples)
        print(f"\n{name}, {checked} boards and {checked * len(ORIGINS)} distance rows verified")
        print("Median ms and paired ratio of full to method lifetime")
        print("method    input   setup   edits    cold  second    warm   close   total   ratio  searches")
        base = [columns(s)[-1] for s in group["full"]]
        for mode, samples in group.items():
            table = [columns(s) for s in samples]
            speed = median(t / row[-1] for t, row in zip(base, table))
            searches = sum(x[4] for x in samples[0]["trace"])
            print(f"{mode:8}" + "".join(f"{median(v)/1e6:8.3f}" for v in zip(*table))
                  + f"{speed:8.2f}{searches:9d}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=7)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--check", action="store_true", help="also exhaust three-stop changes")
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("expected positive trial count")
    if args.check:
        checks()
    result = benchmark(args.trials)
    if args.json:
        print(json.dumps(result, separators=(",", ":")))
    else:
        display(result)
        if args.check:
            print("All checks passed, including 173056 three-stop transitions.")
