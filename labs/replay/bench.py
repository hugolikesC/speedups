"""Paired local CPU benchmark for the sharded telemetry pipeline.

    python3 bench.py
    python3 bench.py --count 16 --size 65536 --trials 5 --json

Graph methods receive a complete workflow. Patch methods receive the same
already-computed list of replacements and retain the preceding state. Every
timed operation reads the terminal report. Cold starts with empty stores and
no previous outputs. The patch methods already have their topology. Input
generation, diffing, store creation and validation of all intermediate results
are outside the timer. Each trial uses new, independent in-memory stores.
The graph runner plans each invocation inside the timer. Direct trusts input
order. Dirty and session build their fixed topology indexes before timing,
then schedule edits (including session heap construction) inside the timer.
The total row sums all timed runs per trial, including cold and every reset.
Setup is measured separately for every method, along with graph generation
and computing the full sequence of replacement lists.

Memo and dirty_memo add one independent Python dictionary per method and
trial to direct and dirty. They cache only compression by operation, version,
byte count, level, zlib runtime and normalized descriptor. The fields and types
are fixed by the fixture. Both trust the pure handlers and reuse references.
Lookup, insertion and recording hits are timed. All methods must match all
oracle outputs at every step. JSON includes their shared reference digests and
per-method trial observations in revision order.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import statistics
import sys
import time
import zlib
from collections import defaultdict
from contextlib import ExitStack

from fixture import CHANGES, make_handlers, make_workflow
from replay import Node, Session, Store, run


GRAPH = ("direct", "fresh", "checkpoints", "update", "memo")
PATCH = ("dirty", "session", "dirty_memo")
METHODS = GRAPH + PATCH
# The first pass returns to base after each edit. Display the first reversion
# separately. The second pass traverses all known revisions without resets.
STEPS = (("cold", "base"), ("repeat", "base")) + tuple(
    step for change in CHANGES for step in (
        (change, change), ("revert" if change == "one" else None, "base")
    )
) + tuple(("warm", change) for change in (*CHANGES, "base"))
CASES = tuple(dict.fromkeys(label for label, _ in STEPS if label is not None)) + ("total",)
RATIOS = (("direct", "update"), ("fresh", "update"),
          ("checkpoints", "update"), ("dirty", "session"),
          ("memo", "update"), ("dirty_memo", "session"))


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def evaluate(node: Node, handlers, outputs):
    inputs = {alias: outputs[source] for alias, source in node.deps.items()}
    return handlers[node.op](node.params, inputs)


class Memo:
    """Compression-only caching specialized to the fixed telemetry schema."""

    def __init__(self):
        self.table = {}
        self.hits = []

    def __call__(self, node, handlers, outputs):
        if node.op != "compress":
            return evaluate(node, handlers, outputs)
        p = node.params
        key = (node.op, node.version, p["size"], p["level"], p["zlib"],
               outputs[node.deps["descriptor"]])
        if key in self.table:
            self.hits.append(node.name)
        else:
            self.table[key] = evaluate(node, handlers, outputs)
        return self.table[key]


def direct(nodes, handlers, evaluator=evaluate):
    """Trust the topological order and pass raw references to the evaluator."""
    outputs = {}
    for node in nodes:
        outputs[node.name] = evaluator(node, handlers, outputs)
    return outputs


class Dirty:
    """Strong in-memory baseline. Recompute the union of affected subgraphs."""

    def __init__(self, nodes, handlers, evaluator=evaluate):
        self.handlers = handlers
        self.evaluator = evaluator
        self.outputs = {}
        self.nodes = {node.name: node for node in nodes}
        self.order = {name: i for i, name in enumerate(self.nodes)}
        self.children = {name: [] for name in self.nodes}
        for node in self.nodes.values():
            for source in node.deps.values():
                self.children[source].append(node.name)

    def apply(self, replacements):
        pending = []
        for node in replacements:
            self.nodes[node.name] = node
            pending.append(node.name)
        if not self.outputs:
            self.outputs = direct(self.nodes.values(), self.handlers, self.evaluator)
            return self.outputs.keys()
        affected = set()
        while pending:
            name = pending.pop()
            if name not in affected:
                affected.add(name)
                pending.extend(self.children[name])
        ordered = sorted(affected, key=self.order.__getitem__)
        for name in ordered:
            self.outputs[name] = self.evaluator(self.nodes[name], self.handlers, self.outputs)
        return ordered


def same_value(a, b):
    """Exact equality for valid JSON values and bytes, including signed zero."""
    if a is b:
        return True
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return a.keys() == b.keys() and all(same_value(v, b[k]) for k, v in a.items())
    if type(a) is list:
        return len(a) == len(b) and all(same_value(x, y) for x, y in zip(a, b))
    if type(a) is float:
        return a.hex() == b.hex()
    return a == b


def changes(before, after):
    """Compute replacements once, without charging either patch method."""
    check(len(before) == len(after), "different node counts")
    result = []
    for a, b in zip(before, after):
        check((a.name, a.deps) == (b.name, b.deps), "patch changed topology")
        if ((a.op, a.version, a.checkpoint) != (b.op, b.version, b.checkpoint)
                or not same_value(a.params, b.params)):
            result.append(b)
    return result


def expected_work(base):
    """Independent expectations for these specific input descriptors."""
    names = {node.name for node in base}
    compressed = {node.name for node in base if node.checkpoint}
    normalized = {node.name for node in base if node.op == "normalize"}
    expected = {
        "one": {"normalize-0", "compress-0", "reduce-0", "check-0", "report"},
        "equivalent": {"normalize-0"},
        "version": compressed,
        "config": names - normalized,
        "all": names,
    }
    check(set(expected) == set(CHANGES), "fixture edit list changed")
    return names, compressed, expected


def measure(method, nodes, edits, handlers, state):
    """Time execution and report access. Return full state only afterwards."""
    start = time.perf_counter_ns()
    if method == "direct":
        outputs = direct(nodes, handlers)
        report = outputs["report"]
    elif method == "memo":
        state.hits.clear()
        outputs = direct(nodes, handlers, state)
        report = outputs["report"]
    elif method in ("dirty", "dirty_memo"):
        if method == "dirty_memo":
            state.evaluator.hits.clear()
        visited = state.apply(edits)
        report = state.outputs["report"]
    elif method == "session":
        event = state.apply(edits, mode="update")
        report = state.output("report")
    else:
        event = run(nodes, handlers, state,
                    mode="fresh" if method == "fresh" else "update",
                    cache="checkpoints" if method == "checkpoints" else "all")
        report = event.outputs["report"]
    elapsed = time.perf_counter_ns() - start

    if method == "direct":
        return elapsed, report, outputs, tuple(outputs), tuple(outputs), (), None
    if method == "dirty":
        return elapsed, report, state.outputs, visited, visited, (), None
    if method in ("memo", "dirty_memo"):
        if method == "memo":
            visited, hits = tuple(outputs), tuple(state.hits)
        else:
            outputs, hits = state.outputs, tuple(state.evaluator.hits)
        reused = set(hits)
        executed = tuple(name for name in visited if name not in reused)
        return elapsed, report, outputs, visited, executed, hits, None
    if method == "session":
        return (elapsed, report, state.outputs(), event.visited, event.executed,
                event.hits, event.changed)
    return (elapsed, report, event.outputs, tuple(event.outputs), event.executed,
            event.hits, None)


def validate(sample, tag, oracle, expected, expected_visits, compressed, changed):
    ns, report, outputs, visited, executed, hits, actual_changed = sample
    check(same_value(report, oracle["report"]) and same_value(outputs, oracle),
          tag + " wrong outputs")
    seen, done, reused = set(visited), set(executed), set(hits)
    check(len(visited) == len(seen) and len(executed) == len(done)
          and len(hits) == len(reused), tag + " duplicate work")
    check(done.isdisjoint(reused) and seen == done | reused, tag + " work partition")
    check(seen == expected_visits, tag + " wrong visits")
    check(done == expected, tag + " wrong executions " + str(sorted(done ^ expected)))
    if actual_changed is not None:
        check(len(actual_changed) == len(changed) and set(actual_changed) == changed,
              tag + " wrong changed set")
    return (ns, 1, len(seen), len(done), len(done & compressed), len(reused))


def benchmark(count=8, size=8192, trials=3):
    if trials < 1:
        raise ValueError("at least one trial is required")
    start = time.perf_counter_ns()
    workflows = {name: make_workflow(count, name, size=size)
                 for name in ("base", *CHANGES)}
    generation_ns = time.perf_counter_ns() - start
    base = workflows["base"]
    names, compressed, expected = expected_work(base)
    handlers = make_handlers()
    oracle = {name: direct(nodes, handlers) for name, nodes in workflows.items()}
    steps = []
    patch_ns = []
    previous = "base"
    for label, target in STEPS:
        nodes = workflows[target]
        start = time.perf_counter_ns()
        patch = changes(workflows[previous], nodes)
        patch_ns.append(time.perf_counter_ns() - start)
        # Verify the dirty baseline independently by a full topological scan.
        edited = {node.name for node in patch}
        affected = names.copy() if label == "cold" else edited.copy()
        for node in nodes:
            if any(source in affected for source in node.deps.values()):
                affected.add(node.name)
        changed = {name for name in names if label == "cold" or
                   not same_value(oracle[previous][name], oracle[target][name])}
        propagated = edited | {node.name for node in nodes
                               if any(src in changed for src in node.deps.values())}
        visits = {"dirty": affected, "dirty_memo": affected,
                  "session": names if label == "cold" else propagated}
        misses = names if label == "cold" else expected.get(label, set())
        compression_only = (names - compressed) | (misses & compressed)
        work = {
            "direct": names, "fresh": names, "dirty": affected,
            "checkpoints": compression_only, "memo": compression_only,
            "dirty_memo": affected & compression_only,
            "update": misses, "session": misses,
        }
        steps.append((label, target, patch, work, visits, changed))
        previous = target

    observations = defaultdict(list)
    raw_trials = []
    setup_ns = {method: [] for method in METHODS}
    for trial in range(trials):
        with ExitStack() as stack:
            raw = {method: [] for method in METHODS}
            state = {"direct": None, "fresh": None}
            offset = trial % len(METHODS)
            for method in METHODS[offset:] + METHODS[:offset]:
                if method in state:
                    setup_ns[method].append(0)
                    continue
                start = time.perf_counter_ns()
                if method == "memo":
                    state[method] = Memo()
                elif method in ("dirty", "dirty_memo"):
                    evaluator = Memo() if method == "dirty_memo" else evaluate
                    state[method] = Dirty(base, handlers, evaluator)
                else:
                    db = stack.enter_context(Store(":memory:"))
                    state[method] = Session(base, handlers, db) if method == "session" else db
                setup_ns[method].append(time.perf_counter_ns() - start)

            totals = defaultdict(lambda: [0] * 6)
            for index, (label, target, patch, work, visits, changed) in enumerate(steps):
                # Rotate methods while retaining the same edit order.
                offset = (trial + index) % len(METHODS)
                for method in METHODS[offset:] + METHODS[:offset]:
                    sample = measure(method, workflows[target], patch, handlers, state[method])
                    values = validate(sample, f"{method}/{target}/{label}", oracle[target],
                                      work[method], visits.get(method, names), compressed,
                                      changed)
                    raw[method].append((values[0], *values[2:]))
                    for case in (("total", label) if label is not None else ("total",)):
                        row = totals[case, method]
                        for i, value in enumerate(values):
                            row[i] += value
            for key, values in totals.items():
                observations[key].append(tuple(values))
            for memo in (state["memo"], state["dirty_memo"].evaluator):
                check(len(memo.table) == 4 * count + 1, "wrong memo table size")
            raw_trials.append(raw)

    rows, paired = [], {}
    for label in CASES:
        for method in METHODS:
            data = observations[label, method]
            counts = data[0][1:]
            check(len(data) == trials and all(v[1:] == counts for v in data),
                  f"{method}/{label} inconsistent counts")
            times = [v[0] for v in data]
            rows.append({
                "case": label, "method": method,
                "input": "patch" if method in PATCH else "graph",
                "runs": counts[0], "visited": counts[1], "executed": counts[2],
                "compressed": counts[3], "hits": counts[4],
                "median_ms": statistics.median(times) / 1_000_000,
                "trial_ns": times,
            })
        paired[label] = {}
        for left, right in RATIOS:
            pairs = list(zip(observations[label, left], observations[label, right]))
            paired[label][f"{left}/{right}"] = (
                statistics.median(a[0] / b[0] for a, b in pairs)
                if all(b[0] > 0 for _, b in pairs) else None)
    return {
        "shards": count, "bytes_per_shard": size, "trials": trials,
        "zlib_runtime": zlib.ZLIB_RUNTIME_VERSION, "nodes": len(base),
        "python_version": ".".join(map(str, sys.version_info[:3])),
        "sqlite_version": sqlite3.sqlite_version,
        "memo_key": ["op", "version", "size", "level", "zlib", "normalized descriptor"],
        "clock": "perf_counter_ns through report read, including writes and scheduling",
        "excluded": "workflow and patch generation, store opening, patch plans, validation",
        "planning": "run plans per call, direct trusts order, session heap built inside timer",
        "setup_ns": setup_ns,
        "workflow_generation_ns": generation_ns,
        "patch_discovery_ns": patch_ns,
        "total_runs_per_trial": len(STEPS),
        "cold": "No outputs, empty in-memory stores, patch plans ready",
        "cases": [label for label, _ in STEPS],
        "revisions": [target for _, target in STEPS],
        "verified_outputs_sha256": {
            name: hashlib.sha256(json.dumps(outputs, sort_keys=True, allow_nan=False,
                                            separators=(",", ":")).encode()).hexdigest()
            for name, outputs in oracle.items()
        },
        "raw_columns": ["time_ns", "visited", "executed", "compressed", "hits"],
        "raw_trials": raw_trials,
        "verified_steps": len(STEPS) * len(METHODS) * trials,
        "rows": rows, "paired_median_ratios": paired,
    }


def display(data):
    print(f"{data['shards']} shards x {data['bytes_per_shard']} bytes, "
          f"{data['nodes']} nodes, {data['trials']} paired trials, "
          f"{data['verified_steps']} full output checks")
    print("Times are median wall milliseconds. Counts and times for warm are totals")
    print("over every prewarmed edit followed by a return to base.")
    print(f"Total sums all {data['total_runs_per_trial']} runs including cold and every reset.")
    print("Cold starts with empty stores and patch plans ready. All changes every shard.")
    print("Graph input for direct, fresh, checkpoints, update, memo. Identical supplied")
    print("patches for dirty, dirty_memo and session. Memo and dirty_memo cache only")
    print("compression in separate dicts. Workflow generation, diff, opening stores,")
    print("patch indexes and validation excluded. Direct trusts topological order.")
    print("Timing includes graph runner planning, edit scheduling (session heap),")
    print("cache writes and terminal report access.")
    print("Separate setup medians in ms, including stores and fixed patch indexes")
    print("  ".join(f"{name} {statistics.median(samples) / 1e6:.4f}"
                    for name, samples in data["setup_ns"].items()))
    print(f"Building all revisions took {data['workflow_generation_ns'] / 1e6:.4f} ms. "
          f"Discovering all patches took {sum(data['patch_discovery_ns']) / 1e6:.4f} ms.")
    print("case        method       runs visited executed compress hits  median_ms")
    for row in data["rows"]:
        print("{case:<11} {method:<12} {runs:>4} {visited:>7} {executed:>8} "
              "{compressed:>8} {hits:>4} {median_ms:>10.4f}".format(**row))
    print("Median paired time ratios. Above 1 means the denominator was faster.")
    print("case       " + "".join(f"{a}/{b}".rjust(21) for a, b in RATIOS))
    for label, ratios in data["paired_median_ratios"].items():
        print(f"{label:<11}" + "".join(f"{v:21.3f}" if v is not None
                                     else "n/a".rjust(21) for v in ratios.values()))


def main():
    parser = argparse.ArgumentParser(description="Verify and time local sharded data pipelines.")
    parser.add_argument("--count", type=int, default=8, help="shards per graph")
    parser.add_argument("--size", type=int, default=8192, help="raw bytes per shard")
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--json", action="store_true", help="include raw paired timings")
    args = parser.parse_args()
    if not 1 <= args.count <= 10000 or args.size < 1 or args.trials < 1:
        parser.error("use 1..10000 shards, positive bytes per shard and at least one trial")
    data = benchmark(args.count, args.size, args.trials)
    if args.json:
        print(json.dumps(data, allow_nan=False, indent=2))
    else:
        display(data)


if __name__ == "__main__":
    main()
