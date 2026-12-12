"""Equal-process comparison of repeated full listings with changed paths."""

import argparse
import gc
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import subprocess
import sys
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from git_history import History, PINNED, REGULAR
from incremental import evaluate, lines, structure

EARLY = tuple(b"""
b0b168455add866aa5bc1caec7386444cac8a1d4
a2e438f92bdecfdd56dc9b74ca3952cc22d30531
9593451baeac04ffb45c53db0dfece0b0ccc2717
8910b27b89f36ce76ee57064c713d7791c9951eb
94b511868f73494b8026d54c1c33f00e1f23b11a
00eaaf84b69078335c8554a7578efbdda528467c
1c8c6c44c2c5f29a1af32c120fb2bee05cdb7d04
8330b76d027717ee0dccf8a2f6947311884aebec
a6f37b53f01f2d6b5abd96c247938b2d0b0725eb
65e2313eb0cb4b564c4b167081526456a8ac845e
e7dd54373c064dab8bb6f0b7bb8fb467cc8fe484
431e91a1ec9767972775704463d6e952f20ffff8
059cfe7d7234fe69bafb29d5fd2cb1d04ccc8667
e70e7e6f8a660a80277197c0449c23bf692a43d6
0f7c739f096833b44aab44e17294e3759f5dd44d
436ac67c373801cb45e3e2d1017221a9238d69a1
""".split())
EMPTY = b"4b825dc642cb6eb9a060e54bf8d69288fbee4904"
PLANS = ("memo", "diff", "batch_full", "batch_delta")


def parse_pairs(raw, edges):
    """Git emits one LF-delimited tree pair, then zero or more NUL-framed changes."""
    pos = 0
    for a, b in edges:
        header = a + b" " + b + b"\n"
        if not raw.startswith(header, pos):
            raise ValueError("Missing Git tree pair")
        pos += len(header)
        patch = {}
        while raw.startswith(b":", pos):
            i = raw.index(b"\0", pos)
            j = raw.index(b"\0", i + 1)
            old, new, _, oid, op = raw[pos + 1:i].split()
            path = raw[i + 1:j]
            if not path.endswith(b".py") or op not in (b"A", b"D", b"M", b"T"):
                raise ValueError("Unexpected Git record")
            if new in REGULAR:
                patch[path] = oid
            elif old in REGULAR:
                patch[path] = None
            pos = j + 1
        yield patch
    if pos != len(raw):
        raise ValueError("Unexpected trailing data")


class Batch(History):
    """The two controls differ only in the old tree of each pair and map reconstruction."""
    def __init__(self, root, commits, delta):
        super().__init__(root, commits)
        self.delta = delta

    def revisions(self):
        rows = self._read("rev-list", "--first-parent", f"--max-count={len(self.commits)}",
                          "--format=%H%x20%T", "--no-commit-header", self.commits[-1].decode())
        revs, trees = zip(*(line.split() for line in reversed(rows.splitlines())))
        if revs != self.commits:
            raise ValueError("Missing first-parent history")
        old = (EMPTY, *trees[:-1]) if self.delta else (EMPTY,) * len(trees)
        edges = list(zip(old, trees))
        args = b"".join(a + b" " + b + b"\n" for a, b in edges)
        raw = self._read("diff-tree", "--stdin", "--always", "-z", "-r", "--raw",
                         "--no-abbrev", "--no-renames", "--no-ext-diff", "--no-textconv",
                         "--", "*.py", data=args)
        self.tables = dict(zip(revs, parse_pairs(raw, edges), strict=True))
        return revs

    def tree(self, rev):
        return self.tables[rev]

    def changes(self, revs, batched):
        for rev in revs[1:]:
            yield self.tables[rev]


def run(root, commits, op, plan):
    if plan in ("memo", "diff"):
        return evaluate(History(root, commits), op, plan)
    if plan not in ("batch_full", "batch_delta"):
        raise ValueError(plan)
    delta = plan == "batch_delta"
    return evaluate(Batch(root, commits, delta), op, "diff" if delta else "memo")


def verify(root, commits):
    def identity(x):
        return x

    reference = evaluate(History(root, commits), identity, "full").snapshots
    for plan in PLANS:
        result = run(root, commits, identity, plan)
        if result.snapshots != reference:
            raise AssertionError(f"Different path bytes in {plan}")
    sizes = [len(t) for t in reference.values()]
    adds = drops = edits = 0
    for prev, cur in zip(commits, commits[1:]):
        a, b = reference[prev], reference[cur]
        adds += len(b.keys() - a.keys())
        drops += len(a.keys() - b.keys())
        edits += sum(a[p] != b[p] for p in a.keys() & b.keys())
    return dict(paths=sizes, added=adds, deleted=drops, modified=edits)


def measure(root, commits, op, rng, rounds):
    results = {plan: dict(ns=[]) for plan in PLANS}
    order = list(PLANS)
    orders = []
    expected = None
    for trial in range(rounds + 1):
        if trial:
            rng.shuffle(order)
        orders.append(order.copy())
        for plan in order:
            gc.collect()
            t = perf_counter_ns()
            report = run(root, commits, op, plan)
            elapsed = perf_counter_ns() - t
            if expected is None:
                expected = report.snapshots
            if report.snapshots != expected:
                raise AssertionError(f"Different result in {plan}")
            if trial:
                if report.stats != results[plan]["stats"]:
                    raise AssertionError("Work counts changed")
                results[plan]["ns"].append(elapsed)
            else:
                results[plan]["stats"] = report.stats
            del report
    return dict(plans=results, warmup=orders[0], order=orders[1:])


def experiment(args):
    rng = Random(args.seed)
    cases = {}
    for label, commits in (("late", PINNED), ("early", EARLY)):
        case = dict(commits=[x.decode() for x in commits], changes=verify(args.history, commits))
        if not args.check_only:
            for op in (lines, structure):
                case[op.__name__] = measure(args.history, commits, op, rng, args.rounds)
        cases[label] = case
    return dict(runtime=platform.python_implementation(), python=platform.python_version(),
                os=platform.system(), machine=platform.machine(), seed=args.seed,
                rounds=0 if args.check_only else args.rounds, cases=cases,
                git=subprocess.check_output(["git", "--version"], text=True).strip())


def show(data):
    print("Median ms across", data["rounds"], "timed rounds")
    for label, case in data["cases"].items():
        print(label, case["changes"])
        for job in ("lines", "structure"):
            if job not in case:
                continue
            times = {name: median(s["ns"]) / 1e6 for name, s in case[job]["plans"].items()}
            ratio = times["batch_full"] / times["batch_delta"]
            print(job, " ".join(f"{p}={t:.3f}" for p, t in times.items()), f"full/delta={ratio:.3f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    opts = parser.add_mutually_exclusive_group(required=True)
    opts.add_argument("--history", type=Path)
    opts.add_argument("--report", type=Path)
    parser.add_argument("--seed", type=int, default=76382)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds must be positive")
    data = json.loads(args.report.read_text()) if args.report else experiment(args)
    if args.json:
        print(json.dumps(data, separators=(",", ":"), allow_nan=False))
    else:
        show(data)
