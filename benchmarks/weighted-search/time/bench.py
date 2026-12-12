#!/usr/bin/env python3
"""Warm wall-clock measurements over the pinned, already disclosed Git files."""
from argparse import ArgumentParser
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import platform
from random import Random
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
DEFAULT_REPO = HERE.parents[2]
PLAN_DIGEST = "34ebc2fe9d6002816883c518e4a46e7f7e9d691cebe2c4e008b5f8ad52cf16df"
SEED = 660731
CYCLES = 2
CAP = Fraction(11, 10)
SOLOS = ("natural", "small_first", "large_first", "implementation_first",
         "checks_first", "documentation_first", "measurement_first", "component_round_robin")
ORDERED = SOLOS + ("earliest", "guarded")
METHODS = ORDERED + ("joined", "join_now")
FREE_SETUP = ("natural", "join_now")


def require(ok, msg):
    if not ok:
        raise AssertionError(msg)


def digest(path):
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def scan(files, pattern):
    needle = pattern.encode("utf-8")
    for blob in files:
        if needle in blob:
            return True
    return False


def pack(files):
    return b"\xff".join(files) if files else None


def joined(data, pattern):
    needle = pattern.encode("utf-8")
    return data is not None and needle in data


def join_now(files, pattern):
    needle = pattern.encode("utf-8")
    return bool(files) and needle in b"\xff".join(files)


def extract(blocks, batch):
    """Separate blobs from a batch already validated by fixture._match."""
    stream = BytesIO(batch)
    result = []
    for block in blocks:
        n = block["bytes"]
        header = f"{block['blob']} blob {n}\n".encode("ascii")
        require(stream.readline() == header, "unexpected Git header")
        blob = stream.read(n)
        require(len(blob) == n and stream.read(1) == b"\n", "unexpected Git framing")
        result.append(blob)
    require(not stream.read(1), "trailing Git data")
    return tuple(result)


def completions(costs, order):
    work = 0
    result = [0]*len(costs)
    for i in order:
        work += costs[i]
        result[i] = work
    return result


def earliest(costs, family):
    due = [sum(costs)+1]*len(costs)
    for order in family:
        work = 0
        for i in order:
            work += costs[i]
            if work < due[i]:
                due[i] = work
    return tuple(sorted(range(len(costs)), key=due.__getitem__))


def schedule(phase):
    rng = Random(SEED+phase)
    for _ in range(CYCLES):
        names = list(METHODS)
        rng.shuffle(names)
        for j in range(len(names)):
            ids = list(range(32))
            if phase:
                rng.shuffle(ids)
            yield names[j:] + names[:j], ids


class Campaign:
    def __init__(self, repo):
        repo = Path(repo).resolve()
        data_dir = repo / "benchmarks/weighted-search"
        solver_dir = repo / "labs/ranked_search/weighted"
        sys.path[:0] = [str(data_dir), str(solver_dir)]
        import baselines
        import fixture
        import guarded
        import weighted
        for source, directory in ((fixture, data_dir), (baselines, data_dir),
                                  (guarded, solver_dir), (weighted, solver_dir)):
            require(Path(source.__file__).resolve().parent == directory, "wrong helper loaded")
        require(digest(HERE/"PLAN.md") == PLAN_DIGEST, "timing plan changed")
        declaration = fixture.declaration()
        data = fixture.load()
        require(data["commit"] == declaration["commit"], "fixture commit")
        blocks = fixture._inventory(repo, declaration)
        require(blocks == data["blocks"], "fixture inventory")
        request = "".join(b["blob"]+"\n" for b in blocks).encode("ascii")
        batch = fixture._git(repo, "cat-file", "--batch", stdin=request)
        require(fixture._match(blocks, declaration["queries"], batch) == data["queries"],
                "content does not reproduce every archived hit set")
        files = extract(blocks, batch)
        costs = tuple(map(len, files))
        require(list(costs) == data["costs"] and len(files) == 338, "costs")
        require(len(data["queries"]) == 32 and set(data["orders"]) == set(SOLOS), "roster")
        self.rebuild = lambda: fixture._orders(blocks, declaration)
        self.supplied = data["orders"]
        require(self.rebuild() == self.supplied, "priority regeneration")
        family = tuple(tuple(self.supplied[m]) for m in SOLOS)
        natural = tuple(range(len(files)))
        require(family[0] == natural, "natural order")
        guarded_plan = guarded.protect(costs, family, CAP)
        by_due = earliest(costs, family)
        due = tuple(map(min, zip(*(completions(costs, seq) for seq in family))))
        require(due == guarded_plan.best and by_due == tuple(sorted(natural, key=due.__getitem__)),
                "earliest completion")
        g = completions(costs, guarded_plan.order)
        fav = completions(costs, natural)
        require(max(Fraction(t, d) for t, d in zip(g, due)) == guarded_plan.deterministic,
                "guarded singleton factor")
        require(all(t <= CAP*f for t, f in zip(g, fav)), "guarded singleton cap")

        def ordered(ids):
            return tuple(files[i] for i in ids)

        self.builders = {m: (lambda seq=seq: ordered(seq)) for m, seq in zip(SOLOS, family)}
        self.builders.update(
            natural=lambda: files,
            earliest=lambda: ordered(earliest(costs, family)),
            guarded=lambda: ordered(guarded.protect(costs, family, CAP).order),
            joined=lambda: pack(files),
            join_now=lambda: files,
        )
        self.patterns = [q["pattern"] for q in data["queries"]]
        self.truth = [bool(q["hits"]) for q in data["queries"]]
        self.ready = {}
        for name in METHODS:
            test = joined if name == "joined" else join_now if name == "join_now" else scan
            self.ready[name] = (test, self.builders[name]())
        orders = dict(zip(SOLOS, family), earliest=by_due, guarded=guarded_plan.order)
        for name, ids in orders.items():
            self.check_setup(name, ordered(ids))
        records = [dict(q, charged={}) for q in data["queries"]]
        for name in ("earliest", "guarded"):
            table = baselines.evaluate(data, orders[name])
            for row, score in zip(records, table["queries"]):
                row["charged"].update(score["by_order"])
                row["charged"][name] = score["extra"]
        sources = {p.name: digest(p) for p in (HERE/"bench.py", HERE/"PLAN.md",
                   data_dir/"fixture.py", data_dir/"baselines.py",
                   solver_dir/"weighted.py", solver_dir/"guarded.py")}
        self.meta = dict(commit=data["commit"], inventory=declaration["inventory"],
                         fixture_sha256=fixture.FIXTURE_SHA256, query_plan_sha256=fixture.PLAN_SHA256,
                         sources=sources, costs=list(costs), cap=str(CAP),
                         factor=str(guarded_plan.deterministic), queries=records,
                         orders={k: list(v) for k, v in orders.items()},
                         packed_bytes=len(self.ready["joined"][1]))

    def check_setup(self, name, value):
        target = self.ready[name][1]
        if name == "joined":
            require(value == target, "packed bytes changed")
        else:
            require(len(value) == len(target) and all(x is y for x, y in zip(value, target)),
                    f"planner changed order for {name}")


def measure(ctx):
    setup, sweeps, lookups = [], [], []
    for order, _ in schedule(0):
        t0 = perf_counter_ns()
        built = ctx.rebuild()
        metadata_ns = perf_counter_ns()-t0
        require(built == ctx.supplied, "regenerated orders changed")
        del built
        times = {}
        for name in order:
            if name in FREE_SETUP:
                times[name] = None
                continue
            build = ctx.builders[name]
            t0 = perf_counter_ns()
            ready = build()
            times[name] = perf_counter_ns()-t0
            ctx.check_setup(name, ready)
            del ready
        setup.append(dict(order=order, metadata_ns=metadata_ns, ns=times))

    for names in (METHODS, reversed(METHODS)):
        for name in names:
            test, source = ctx.ready[name]
            require(all(test(source, q) is ok for q, ok in zip(ctx.patterns, ctx.truth)),
                    "warmup mismatch")

    for order, ids in schedule(1):
        patterns = [ctx.patterns[i] for i in ids]
        expected = [ctx.truth[i] for i in ids]
        times = {}
        for name in order:
            test, source = ctx.ready[name]
            t0 = perf_counter_ns()
            answers = [test(source, pattern) for pattern in patterns]
            times[name] = perf_counter_ns()-t0
            require(len(answers) == 32 and all(a is b for a, b in zip(answers, expected)),
                    f"batch mismatch for {name}")
            del answers
        sweeps.append(dict(order=order, queries=ids, ns=times))

    for order, ids in schedule(2):
        times = {m: [0]*32 for m in METHODS}
        for i in ids:
            pattern = ctx.patterns[i]
            for name in order:
                test, source = ctx.ready[name]
                t0 = perf_counter_ns()
                answer = test(source, pattern)
                times[name][i] = perf_counter_ns()-t0
                require(answer is ctx.truth[i], f"lookup mismatch for {i} by {name}")
        lookups.append(dict(order=order, queries=ids, ns=times))
    return dict(schema=1, seed=SEED, cycles=CYCLES, python=platform.python_version(),
                implementation=platform.python_implementation(), machine=platform.machine(),
                system=platform.system(), data=ctx.meta, setup=setup, sweeps=sweeps, lookups=lookups)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=DEFAULT_REPO,
                        help="local speedups repository with the pinned Git objects")
    opts = parser.parse_args()
    print(json.dumps(measure(Campaign(opts.repo)), sort_keys=True, allow_nan=False))
