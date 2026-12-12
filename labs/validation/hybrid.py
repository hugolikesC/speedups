#!/usr/bin/env python3
"""Post-hoc calendar experiment. Reuse exact positions, then exact event bytes.

Place beside transfer.py. The Hybrid class itself needs only the standard
library and transfer.py. Benchmarking imports the published validation lab.
"""
import argparse
from collections import OrderedDict
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns, process_time_ns

import transfer as study

METHODS = ("plain", "whole", "published", "entries", "rolling", "hybrid")
ORDER_SEED = 817113


class Positives:
    """Bounded FIFO of validated bodies. Generation identity guards stale entries."""
    def __init__(self, capacity, max_body):
        if type(capacity) is not int or capacity <= 0:
            raise ValueError("capacity must be a positive integer")
        if type(max_body) is not int or max_body <= 0:
            raise ValueError("max_body must be a positive integer")
        self.capacity = capacity
        self.max_body = max_body
        self.table = OrderedDict()
        self.current = object()
        self.hits = self.checked = self.evictions = self.bypasses = 0

    def accept(self, body):
        if len(body) > self.max_body:
            self.bypasses += 1
            self.checked += 1
            return self.parse(body)
        generation = self.table.get(body)
        if generation is self.current:
            self.hits += 1
            return True
        self.checked += 1
        if not self.parse(body):
            return False
        if generation is not None:
            # Re-admit a stale entry at the back of the FIFO.
            self.table.move_to_end(body)
        elif len(self.table) == self.capacity:
            self.table.popitem(last=False)
            self.evictions += 1
        self.table[body] = self.current
        return True


class Hybrid(study.Rolling):
    """Single-stream validator for transfer.SCHEMA. Call board with immutable bytes."""
    def __init__(self, capacity=1024, max_body=1024):
        self.memo = Positives(capacity, max_body)
        super().__init__()
        self.memo.parse = self.event
        self.event = self.memo.accept

    @property
    def ref(self):
        return self._stored if self._epoch is self.memo.current else ()

    @ref.setter
    def ref(self, value):
        self._stored = value
        self._epoch = self.memo.current

    def reset(self):
        """O(1) logical invalidation. Old bytes stay bounded until replaced or freed."""
        self.memo.current = object()

    def info(self):
        stats = super().info()
        memo = self.memo
        stats["lookups"] = stats.pop("checked")
        stats.update(checked=memo.checked, hits=memo.hits, bypasses=memo.bypasses,
                     evictions=memo.evictions, entries=len(memo.table),
                     active=sum(v is memo.current for v in memo.table.values()),
                     memo_bytes=sum(map(len, memo.table)))
        # Count physically retained frames even when reset hid the reference.
        stats["retained"] = sum(len(block)+sum(map(len, group))
                                for block, group in self._stored) + stats["memo_bytes"]
        return stats


def methods(name, validator, cap):
    if name == "hybrid":
        hybrid = Hybrid()
        return hybrid.board, hybrid.info
    return study.methods(name, validator, cap)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def verify(validator):
    samples = list(study.probes())
    for name in METHODS:
        test, _ = methods(name, validator, 16)
        for label, doc, want in samples:
            owner = test.__self__ if name in ("rolling", "hybrid") else None
            saved = owner.ref if owner else None
            require(test(doc) is want, f"{name} disagreed on {label}")
            if owner and not want:
                require(saved is owner.ref, "a rejected program replaced the reference")

    for settings in ({"capacity": 0}, {"capacity": True}, {"max_body": -1}):
        try:
            Hybrid(**settings)
        except ValueError:
            continue
        raise AssertionError("invalid bound accepted")

    # All positions change, including which event owns the closing bracket.
    events = [study.event(i) for i in range(study.COUNT)]
    before = study.frame(events)
    rotated = study.frame(events[1:] + events[:1])
    h = Hybrid()
    require(h.board(before) and h.board(rotated), "rotation")
    require(h.memo.checked == h.memo.hits == len(events), "exact body reuse after rotation")
    old, table, token = h.ref, h.memo.table, h.memo.current
    h.reset()
    h.reset()
    require(h.ref == () and h._stored is old, "reset of positions")
    require(table is h.memo.table and len(table) == len(events)
            and all(v is token for v in table.values()) and h.info()["active"] == 0,
            "logical reset of body keys")
    require(h.board(rotated) and h.memo.checked == 2*len(events), "recheck after reset")
    require(h.board(rotated) and h.skipped == len(events), "normal operation after reset")

    # An independently valid child may survive a bad parent. A bad child may not.
    h = Hybrid()
    broken = study.defect(events[1], "syntax")
    require(not h.board(study.frame([events[0], broken])), "broken second row")
    require(not h.ref and list(h.memo.table) == events[:1], "partial validity")
    require(h.board(study.frame(events[:2])) and h.memo.hits == 1, "repair after rejection")
    require(not h.board(study.frame([events[0], broken])), "repeated broken row")

    h = Hybrid(max_body=64)
    require(h.board(before) and h.board(rotated) and not h.memo.table
            and h.memo.bypasses == 2*len(events), "oversize bodies bypass body cache")

    # Small FIFO, random edits, recurrent malformed input and occasional resets.
    rng = Random(ORDER_SEED)
    h = Hybrid(capacity=3, max_body=210)
    reference = study.Plain()
    seq = events[:20]
    bad = 0
    for i in range(400):
        if i % 19 == 0:
            h.reset()
        pos = rng.randrange(len(seq))
        if i % 5 == 0:
            seq = seq[pos:] + seq[:pos]
        elif i % 5 == 1:
            seq.insert(pos, rng.choice(events[:40]))
        elif i % 5 == 2:
            seq.pop(pos)
        else:
            seq[pos] = rng.choice(events[:40])
        rows = seq.copy()
        if i % 3 == 1:
            rows[rng.randrange(len(rows))] = study.defect(rng.choice(events), rng.choice(study.DEFECTS))
        doc = study.frame(rows)
        want = reference.board(doc)
        require(want == (i % 3 != 1), "unexpected damage label")
        saved = h.ref
        require(h.board(doc) is want, f"tiny cache disagreement on edit {i}")
        if not want:
            bad += 1
            require(h.ref is saved, "rejection in tiny cache changed reference")
        info = h.info()
        require(info["entries"] <= 3 and info["memo_bytes"] <= 630, "retention bound")
        require(info["lookups"] == info["hits"] + info["checked"], "child accounting")
    require(h.memo.evictions and h.memo.bypasses, "untested FIFO boundary")
    return dict(probes=len(samples), negative=sum(not want for _, _, want in samples),
                methods=len(METHODS), tiny_edits=400, tiny_invalid=bad,
                tiny_evictions=h.memo.evictions, tiny_bypasses=h.memo.bypasses,
                rotation=len(events), reset_rechecks=len(events))


def trial(name, validator, rows, cap):
    fresh = [memoryview(row).tobytes() for row in rows]
    t0 = perf_counter_ns()
    c0 = process_time_ns()
    test, info = methods(name, validator, cap)
    out = [test(fresh[0])]
    c1 = process_time_ns()
    t1 = perf_counter_ns()
    out.extend(map(test, fresh[1:]))
    c2 = process_time_ns()
    t2 = perf_counter_ns()
    return out, dict(first_cpu=c1-c0, all_cpu=c2-c0, first_wall=t1-t0, all_wall=t2-t0), info()


def measure(case, examples, validator, rounds):
    rows, truth = zip(*examples)
    cap = max(1, min(1024, (study.LIMIT+study.LIMIT//2)//max(map(len, rows))))
    order = list(METHODS)
    Random(ORDER_SEED+len(rows)+sum(case.encode())).shuffle(order)
    trials, counters = [], {}
    for _ in range(rounds):
        times = {}
        for name in order:
            out, times[name], info = trial(name, validator, rows, cap)
            require(all(type(x) is bool for x in out) and tuple(out) == truth,
                    f"incorrect {case} decision by {name}")
            require(counters.setdefault(name, info) == info, "inconsistent counters")
        trials.append(dict(order=list(order), ns=times))
        order = order[1:] + order[:1]
    medians = {name: {k: median(r["ns"][name][k] for r in trials) for k in times[name]}
               for name in METHODS}
    digest = sha256()
    for buf in rows:
        digest.update(len(buf).to_bytes(8, "little"))
        digest.update(buf)
    return dict(name=case, rows=len(rows), unique=len(set(rows)), invalid=truth.count(False),
                bytes=sum(map(len, rows)), max_bytes=max(map(len, rows)), whole_capacity=cap,
                digest=digest.hexdigest(), decisions=truth, medians_ns=medians,
                stats=counters, trials=trials)


def table(record, metric):
    print("Case | Rows | Invalid | Plain | Whole LRU | Published | Event LRU | Rolling | Hybrid")
    print("---|---:|---:|---:|---:|---:|---:|---:|---:")
    for row in record["cases"]:
        times = row["medians_ns"]
        print(" | ".join([row["name"], str(row["rows"]), str(row["invalid"])]
                         + [f"{times[m][metric]/1e6:.3f}" for m in METHODS]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lab", type=Path, default=Path(__file__).resolve().parent)
    p.add_argument("--check", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--report", type=Path)
    p.add_argument("--rounds", type=int, default=6)
    p.add_argument("--metric", choices=("all_cpu", "all_wall", "first_cpu", "first_wall"),
                   default="all_cpu")
    opts = p.parse_args()
    if opts.report:
        table(json.loads(opts.report.read_bytes()), opts.metric)
        return
    if opts.rounds < 1:
        p.error("rounds must be positive")
    sys.path.insert(0, str(opts.lab.resolve().parent))
    from validation import Validator
    source = Path(sys.modules[Validator.__module__].__file__)
    if not source.resolve().is_relative_to(opts.lab.resolve()):
        raise RuntimeError("specify the published validation lab with --lab")
    checks = verify(Validator)
    if opts.check:
        print("PASS", checks)
        return
    cases = []
    for name, examples in study.programs():
        cases.append(measure(name, examples, Validator, opts.rounds))
        if opts.json:
            print("verified", name, file=sys.stderr, flush=True)
    record = dict(schema=1, post_hoc=True, seed=study.SEED, order_seed=ORDER_SEED,
                  rounds=opts.rounds, python=platform.python_version(),
                  machine=platform.machine(), os=platform.system(), checks=checks,
                  validator_sha256=sha256(source.read_bytes()).hexdigest(),
                  transfer_sha256=sha256(Path(study.__file__).read_bytes()).hexdigest(),
                  hybrid_sha256=sha256(Path(__file__).read_bytes()).hexdigest(), cases=cases)
    if opts.json:
        print(json.dumps(record, sort_keys=True, allow_nan=False))
    else:
        table(record, opts.metric)


if __name__ == "__main__":
    main()
