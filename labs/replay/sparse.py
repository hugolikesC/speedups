"""Integer sensor calibration with sparse edits and many downstream consumers.

Each of B stations combines two readings, evaluates K candidate gains and
sums the results. One root sums the station reports. The graph has B(K+4)+1
nodes and B(2K+3) edges. A simultaneous +1 and -1 transfer leaves the
combined reading unchanged. Session and a simple integer cutoff visit three
nodes, while unconditional dirty propagation visits K+5. Increasing one
reading by 10000 instead changes every affected result. All three incremental
methods visit K+4 nodes. Direct always visits the full graph.

Run python3 sparse.py or python3 sparse.py --trials 5 --json. The timer in
bench.measure includes reading the report. Graph preparation, patch creation,
store setup, and checking every intermediate value are outside the timer.
The edit total sums the four post-initialization timings within each trial.
The full total also includes the cold start. The last two shapes have
similar node counts and different fan-out from the edited subtotal.
"""

import argparse
import json
from heapq import heapify, heappop, heappush
from statistics import median

from bench import Dirty, changes, check, direct, evaluate, measure, validate
from replay import Node, Session, Store


METHODS = ("direct", "dirty", "cutoff", "session")
CASES = ("cold", "transfer", "undo-transfer", "increase", "undo-increase")
SHAPES = ((4, 16), (16, 128), (4, 512))
HANDLERS = {
    "read": lambda p, x: p["reading"],
    "sum": lambda p, x: sum(x.values()),
    "gain": lambda p, x: (x["raw"] * (10000 + p["index"]) + 5000) // 10000,
}


class Cutoff(Dirty):
    """Trusted integer-only baseline. Stop as soon as the current value is equal."""

    def apply(self, replacements):
        if not self.outputs:
            return super().apply(replacements)
        pending = []
        for node in replacements:
            self.nodes[node.name] = node
            pending.append((self.order[node.name], node.name))
        heapify(pending)
        scheduled = {name for _, name in pending}
        visited = []
        while pending:
            _, name = heappop(pending)
            visited.append(name)
            value = evaluate(self.nodes[name], self.handlers, self.outputs)
            if self.outputs[name] != value:
                self.outputs[name] = value
                for child in self.children[name]:
                    if child not in scheduled:
                        scheduled.add(child)
                        heappush(pending, (self.order[child], child))
        return visited


def sensors(b, k):
    nodes, stations = [], {}
    for i in range(b):
        a = 40000 * (i + 1)
        readings = {"x": a, "y": a + 20001 + (487 * i + 37) % 9999}
        for key, reading in readings.items():
            nodes.append(Node(f"{i}/{key}", "read", "1", {"reading": reading}))
        raw = f"{i}/raw"
        nodes.append(Node(raw, "sum", "1", {}, {key: f"{i}/{key}" for key in readings}))
        gains = {}
        for j in range(1, k + 1):
            gains[str(j)] = f"{i}/g{j}"
            nodes.append(Node(gains[str(j)], "gain", "1", {"index": j}, {"raw": raw}))
        stations[str(i)] = f"station{i}"
        nodes.append(Node(stations[str(i)], "sum", "1", {}, gains))
    return nodes + [Node("report", "sum", "1", {}, stations)]


def experiment(b, k, trials):
    if min(b, k, trials) < 1:
        raise ValueError("station count, gain count and trials must be positive")
    base = sensors(b, k)
    names = {n.name for n in base}
    edges = sum(len(n.deps) for n in base)
    check(len(names) == b * (k + 4) + 1 and edges == b * (2 * k + 3), "graph size")
    baseline = direct(base, HANDLERS)["report"]
    delta = 10000 * k + k * (k + 1) // 2
    rows = {label: {method: [] for method in METHODS} for label in CASES}
    work = {label: {} for label in CASES}
    for trial in range(trials):
        i = trial % b
        x, y, raw = f"{i}/x", f"{i}/y", f"{i}/raw"
        fan = {f"{i}/g{j}" for j in range(1, k + 1)} | {f"station{i}", "report"}
        with Store(":memory:") as db:
            states = {"direct": None, "dirty": Dirty(base, HANDLERS),
                      "cutoff": Cutoff(base, HANDLERS),
                      "session": Session(base, HANDLERS, db)}
            previous = base
            for r, label in enumerate(CASES):
                edits = {x: 1, y: -1} if r == 1 else {x: 10000} if r == 3 else {}
                nodes = [
                    Node(n.name, "read", "1", {"reading": n.params["reading"] + edits[n.name]})
                    if n.name in edits else n for n in base
                ]
                patch = changes(previous, nodes)
                oracle = direct(nodes, HANDLERS)
                check(oracle["report"] == baseline + (delta if r == 3 else 0), "gain sum")
                if r == 0:
                    changed = affected = visited = names
                elif r in (1, 2):
                    changed, visited = {x, y}, {x, y, raw}
                    affected = visited | fan
                else:
                    changed = affected = visited = {x, raw} | fan
                expected = {"direct": names, "dirty": affected,
                            "cutoff": visited, "session": visited}
                start = (trial + r) % len(METHODS)
                for method in METHODS[start:] + METHODS[:start]:
                    runner = "dirty" if method == "cutoff" else method
                    sample = measure(runner, nodes, patch, HANDLERS, states[method])
                    seen = expected[method]
                    done = set() if method == "session" and label.startswith("undo") else seen
                    result = validate(sample, label, oracle, done, seen, set(), changed)
                    rows[label][method].append(result[0])
                    cost = dict(visited=result[2], executed=result[3], hits=result[5])
                    check(work[label].setdefault(method, cost) == cost, "work changed by trial")
                previous = nodes
    for total, labels in (("edit-total", CASES[1:]), ("full-total", CASES)):
        rows[total], work[total] = {}, {}
        for method in METHODS:
            times = zip(*(rows[label][method] for label in labels))
            rows[total][method] = [sum(t) for t in times]
            work[total][method] = {
                field: sum(work[label][method][field] for label in labels)
                for field in ("visited", "executed", "hits")
            }
    return {"stations": b, "gains": k, "nodes": len(names), "edges": edges,
            "trials": trials, "base_report": baseline, "increase": delta,
            "work": work, "trial_ns": rows}


def display(data):
    print(f"\n{data['stations']} stations x {data['gains']} gains, "
          f"{data['nodes']} nodes, {data['edges']} edges")
    print("                 visited nodes         session      median wall microseconds")
    print("case          direct dirty cutoff session exec hits    direct     dirty    cutoff   session")
    for label, row in data["trial_ns"].items():
        cost = data["work"][label]
        full, dirty, cutoff, seen = (cost[m]["visited"] for m in METHODS)
        done, hits = cost["session"]["executed"], cost["session"]["hits"]
        times = "".join(f"{median(row[m]) / 1000:10.1f}" for m in METHODS)
        print(f"{label:14} {full:5} {dirty:5} {cutoff:6} {seen:7} {done:4} {hits:4}{times}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--trials", type=int, default=5)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    data = [experiment(b, k, args.trials) for b, k in SHAPES]
    if args.json:
        print(json.dumps(data, indent=2))
    else:
        print(f"{args.trials} paired trials per graph, report read included, setup excluded.")
        print("Edit totals combine four changes per trial. Full totals include the cold start.")
        for case in data:
            display(case)
