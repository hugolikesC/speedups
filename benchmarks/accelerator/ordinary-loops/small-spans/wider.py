"""A follow-up on 192 older functions outside the design set."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
import runpy
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from sample import Accelerator, BASE, NAMES, digests, early, route
from speedups.loops import _short

SETS = {
    "Expressions": "expressions/applications",
    "Remainders": "remainders/applications",
    "Routes": "routes/applications",
    "Transfer": "routes/transfer",
    "Combined": "combinations/applications",
    "Field": "field/applications",
    "More combinations": "combinations/fresh",
    "Varied": "plain-sums/transfer/applications",
}
SEEDS = (19051187, 70481993)
SIZES = (8, 4096)
VERSIONS = ("313", "315")
TURNS = (1, 2)
BLOCKS = 9
BUILD = f"{sys.version_info.major}{sys.version_info.minor}"


def plan(turn):
    rng = Random(2261805)
    jobs = []
    for group in SETS:
        for key in NAMES:
            for n in SIZES:
                order = []
                for _ in range(BLOCKS):
                    block = [0, 1, 2]
                    rng.shuffle(block)
                    order.extend(block)
                jobs.append((group, key, n, order if turn == 1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn == 1 else jobs[::-1]


def encode(args):
    return json.dumps(args, separators=(",", ":"), allow_nan=False).encode("ascii")


def task(turn, group, key, n):
    path = BASE / SETS[group] / key / "workload.py"
    app = runpy.run_path(str(path))
    f = app["total"]
    seed = SEEDS[turn-1] + NAMES.index(key)
    params = (seed, n, 4 if n == 8 else 17) if group == "Expressions" else (seed, n)
    args = app["generate"](*params)
    data = encode(args)
    assert type(args) is tuple and tuple(json.loads(data)) == args
    expected = f(*args)
    assert type(expected) is int and encode(args) == data
    if group == "Varied":
        assert app["check"](*args) == expected and encode(args) == data
    selected = route(f, args, {})
    names = f.__code__.co_names
    if "range" not in names or set(names).difference(("range", "sum", "len", "divmod", "min")):
        release = "unrelated"
    else:
        release = "small" if _short(f, args, {}) else "plan"
    trial = early.tiny(f, args)
    assert (release == "plan" and not trial) or selected == "original"
    assert Accelerator(verify=True).run_loop(f, *args) == expected and encode(args) == data
    assert early.attempt(Accelerator(verify=True), f, *args) == expected and encode(args) == data
    tag = [group, key, seed, n, sha256(path.read_bytes()).hexdigest(),
           sha256(data).hexdigest(), selected, str(expected)]
    return tag, [release, trial], f, args, data, expected


def sources():
    return dict(digests(), wider=sha256(Path(__file__).read_bytes()).hexdigest())


def record(turn, dest):
    with dest.open("x", encoding="ascii") as out:
        head = dict(turn=turn, python=platform.python_version(), system=platform.system(),
                    cpu=platform.machine(), sources=sources())
        print(json.dumps(head, separators=(",", ":")), file=out, flush=True)
        for group, key, n, order in plan(turn):
            tag, policy, f, args, data, want = task(turn, group, key, n)
            times = []
            for k in order:
                if k == 0:
                    start = perf_counter_ns()
                    value = f(*args)
                elif k == 1:
                    start = perf_counter_ns()
                    value = Accelerator().run_loop(f, *args)
                else:
                    start = perf_counter_ns()
                    value = early.attempt(Accelerator(), f, *args)
                elapsed = perf_counter_ns() - start
                assert elapsed > 0 and type(value) is int and value == want
                assert encode(args) == data
                times.append(elapsed)
            print(json.dumps([tag, policy, times], separators=(",", ":")), file=out, flush=True)
    print("Checked", dest.name, flush=True)


def read():
    builds, groups = {}, {}
    assert plan(2) == [(g, k, n, order[::-1]) for g, k, n, order in reversed(plan(1))]
    for turn in TURNS:
        expected = [task(turn, g, k, n)[:2] for g, k, n, _ in plan(turn)]
        for version in VERSIONS:
            fn = HERE / "measurements" / f"wider-{version}-{turn}.jsonl"
            lines = fn.read_bytes().splitlines()
            assert len(lines) == 385
            head = json.loads(lines[0])
            assert head["system"] == "Darwin" and head["cpu"] == "arm64" and head["turn"] == turn
            assert head["sources"] == sources() and head["python"].startswith(f"3.{version[1:]}.")
            assert head["python"] == builds.setdefault(version, head["python"])
            for i, (g, k, n, order) in enumerate(plan(turn)):
                tag, policy, ts = json.loads(lines[i+1])
                assert tag == expected[i][0]
                # The release includes implicit small integers on 3.14+.
                # Verify both routing flags on the recording minor version.
                if version == BUILD:
                    assert policy == expected[i][1], (tag, policy)
                old, new = policy
                assert old in ("small", "plan", "unrelated") and type(new) is bool
                assert (old == "plan" and not new) or tag[-2] == "original"
                assert len(ts) == len(order) and all(type(x) is int and x > 0 for x in ts)
                assert all(order.count(j) == BLOCKS for j in range(3))
                costs = [median(t for t, x in zip(ts, order) if x == j) for j in range(3)]
                for label in ("All", g):
                    batch = groups.setdefault((label, n, version, turn), {})
                    batch[g, k] = (costs, old, new, tag[-2])
    assert len(groups) == 72
    for (g, _, _, _), batch in groups.items():
        assert len(batch) == (192 if g == "All" else 24)
    return builds, groups


def total(batch, i):
    return sum(row[0][i] for row in batch.values())


def ratio(batch, i):
    return total(batch, i) / total(batch, 2)


def exits(batch):
    return sum(old == "plan" and hit for _, old, hit, _ in batch.values())


def lines(builds, groups):
    passes = [(v, t) for v in VERSIONS for t in TURNS]
    win = all(10*total(groups["All", 8, v, t], 1) > 11*total(groups["All", 8, v, t], 2)
              for v, t in passes)
    safe = all(11*total(groups["All", 4096, v, t], 1) >= 10*total(groups["All", 4096, v, t], 2)
               for v, t in passes)
    out = ["# Wider comparison across 192 programs", "",
           "The [decision rule](WIDER-PLAN.md) requires a gain above 10% over 0.43 on all "
           "four small passes and a cost increase of at most 10% on every larger pass. "
           "Each pass compares the sums of the per-program medians. Ratios above one favour the trial.", "",
           f"The small-call requirement **{'passed' if win else 'failed'}**. "
           f"The larger-call requirement **{'passed' if safe else 'failed'}**.", "",
           "## First call with imports ready", "",
           "Times are mean microseconds per program. Reads count the calls sent to source analysis by 0.43. "
           "Saved counts the ones intercepted by the trial. Shortcuts count arithmetic replacements. "
           "The final column counts cases where the trial took less, equal or more time than 0.43.", "",
           "| Size | Python | Pass | Reads | Saved | Shortcuts | Direct µs | 0.43 µs | Trial µs | Direct / trial | 0.43 / trial | Faster / tied / slower |",
           "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for n in SIZES:
        for v, t in passes:
            batch = groups["All", n, v, t]
            reads = sum(old == "plan" for _, old, _, _ in batch.values())
            advanced = sum(route != "original" for _, _, _, route in batch.values())
            signs = [(r[1] > r[2]) - (r[1] < r[2]) for r, _, _, _ in batch.values()]
            counts = "/".join(str(signs.count(i)) for i in (1, 0, -1))
            row = f"| {n:,} | {builds[v]} | {t} | {reads} | {exits(batch)} | {advanced} |"
            for i in range(3):
                row += f" {total(batch, i)/192000:.3f} |"
            out.append(row + f" {ratio(batch, 0):.4f}× | {ratio(batch, 1):.4f}× | {counts} |")
    out.extend(["", "## Variation by group", "",
                "Every group has 24 functions. Each interval covers four passes. The last column lists "
                "the smallest individual 0.43/trial ratio, its function key and the Python version and pass.", "",
                "| Group | Size | Reads saved | Direct / trial | 0.43 / trial | Worst vs 0.43 |",
                "| --- | ---: | ---: | ---: | ---: | --- |"])
    for g, path in SETS.items():
        for n in SIZES:
            batches = [groups[g, n, v, t] for v, t in passes]
            saved = [exits(b) for b in batches]
            row = f"| [{g}](../{path}) | {n:,} | {min(saved)}–{max(saved)} |"
            for i in (0, 1):
                rr = [ratio(b, i) for b in batches]
                row += f" {min(rr):.4f}–{max(rr):.4f}× |"
            worst, k, v, t = min((r[1]/r[2], key, v, t) for v, t in passes
                                  for (_, key), (r, _, _, _) in groups[g, n, v, t].items())
            out.append(row + f" {worst:.4f}× ({k}, {builds[v]}, {t}) |")
    return "\n".join(out) + "\n"


def verify(write=False):
    report = lines(*read())
    target = HERE / "WIDER.md"
    if write:
        target.write_text(report, encoding="utf-8")
    else:
        assert report == target.read_text(encoding="utf-8")
    print("Verified 41,472 calls across eight groups")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("record", "write", "verify"))
    parser.add_argument("--turn", type=int, choices=TURNS)
    parser.add_argument("--dest", type=Path)
    a = parser.parse_args()
    if a.action == "record":
        if not a.turn or not a.dest:
            parser.error("record requires --turn and --dest")
        a.dest.mkdir(parents=True, exist_ok=True)
        record(a.turn, a.dest / f"wider-{BUILD}-{a.turn}.jsonl")
    else:
        verify(a.action == "write")
