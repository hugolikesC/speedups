"""Check path deltas and bounded blob reads against full recomputation."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryFile

HERE = Path(__file__).resolve().parent
NEXT = HERE.parent
sys.path.insert(0, str(NEXT))
import trials as prior
from inputs import ALL, CASES, answers, details, jobs
from space import memory
from work import digest, encoded, require
from trial import read

METHODS = {"lines": ("tree", "chunks", "delta", "combined"),
           "structure": ("tree", "fused", "delta", "cached")}
GROUPS = {"catalog": ("metadata", "directories"), "large": ("transfer",),
          "web": ("requests", "flask"), "code": ("pytest",), "self": ("speedups",)}
TRACE = [list(METHODS["lines"]), list(reversed(METHODS["lines"])),
         ["delta", "tree", "combined", "chunks"]]


def sources():
    pins = prior.sources()
    require(pins == read(NEXT / "sources.json"), "earlier source pins")
    other = ("PLAN.md", "experiment.py", "worker.py", "../chunks/chunks.py", "../delta/delta.py",
             "../space/memory.py", "../sources.json")
    return {**{"../" + p: h for p, h in pins.items()},
            **{p: digest((HERE / p).read_bytes()) for p in other}}


def counters(work, plan):
    if plan in ("tree", "fused", "chunks"):
        return work["tree"]
    requests = 0
    result = []
    for row in work["memory"]:
        requests += 1 + row["checks"]
        result.append(dict(**row, requests_total=requests))
        result[-1]["git_total"] = 2
    return result


def execute(repo, ids, job, plan):
    if plan in ("tree", "fused"):
        return prior.execute(repo, ids, job, plan)
    return prior.invoke(repo, ids, job, plan, HERE / "worker.py")


def observe(repo, ids, plan):
    if plan == "tree":
        return memory.measure(repo, ids, plan)
    command = [*prior.PYTHON, "-c", memory._CHILD, str(HERE / "worker.py"), "--repo",
               str(repo), "--job", "lines", "--plan", plan, "--stats"]
    with TemporaryFile() as log:
        snapshots, total, lengths = memory._session(command, ids, log)
        log.seek(0)
        work, current, peak = memory._diagnostics(log, lengths)
    return dict(plan=plan, peak_bytes=peak, final_bytes=current, snapshots=snapshots,
                all=total, work=work)


def run(repo, name):
    ids, work, truth = details(name)
    counts = prior.first.expected(repo, ids)
    require(counts == [{k: v for k, v in r.items() if k not in ("git_total", "requests_total")}
                       for r in work["tree"]], "unexpected history")
    record = dict(ids=ids, jobs={})
    for job in jobs(name):
        expected = answers(repo, ids, job)
        require(prior.first.fingerprints(expected) == truth[job]["snapshots"], "reference drift")
        runs = []
        for i, order in enumerate(prior.schedule(name, job, METHODS[job])):
            print(name, job, i, *order, file=sys.stderr, flush=True)
            reports = {}
            for plan in order:
                replies, stats, ticks = execute(repo, ids, job, plan)
                require(replies == expected and encoded(stats) == encoded(counters(work, plan)),
                        (name, job, plan, "worker reply or counts"))
                reports[plan] = dict(intervals_ns=ticks, total_ns=sum(ticks),
                                     output=digest(encoded(prior.first.fingerprints(replies))),
                                     work=digest(encoded(stats)))
            runs.append(dict(order=order, results=reports))
        record["jobs"][job] = runs
    return record


def verify_sample(name, item):
    ids, work, truth = details(name)
    require(item["ids"] == ids and set(item["jobs"]) == set(jobs(name)), "case inputs")
    for job, rows in item["jobs"].items():
        orders = prior.schedule(name, job, METHODS[job])
        for row, order in zip(rows, orders, strict=True):
            require(order == row["order"] and set(order) == set(row["results"]), "schedule")
            for plan, report in row["results"].items():
                ticks = report["intervals_ns"]
                require(len(ticks) == len(ids) + 1 and all(type(t) is int and t > 0 for t in ticks)
                        and type(report["total_ns"]) is int and sum(ticks) == report["total_ns"],
                        "clock")
                require(report["work"] == digest(encoded(counters(work, plan)))
                        and report["output"] == digest(encoded(truth[job]["snapshots"])),
                        "worker report")


def verify(data, group):
    require(digest(encoded({k: v for k, v in data.items() if k != "sha256"})) == data["sha256"],
            "record digest")
    require(sources() == data["sources"] == read(HERE / "sources.json"), "source pins")
    require(group == data["group"] and data["seed"] == prior.SEED, "design")
    for k in ("python", "implementation", "system", "machine", "git"):
        require(type(data[k]) is str and data[k], "environment")
    if group == "trace":
        ids, work, truth = details("transfer")
        require(ids == data["ids"], "trace history")
        for order, rows in zip(TRACE, data["traces"], strict=True):
            for plan, row in zip(order, rows, strict=True):
                require(row["plan"] == plan and row["snapshots"] == truth["lines"]["snapshots"]
                        and row["all"] == truth["lines"]["all"]
                        and encoded(row["work"]) == encoded(counters(work, plan)), "trace evidence")
                require(type(row["peak_bytes"]) is type(row["final_bytes"]) is int
                        and 0 <= row["final_bytes"] <= row["peak_bytes"] and row["peak_bytes"] > 0,
                        "traced bytes")
    else:
        require(set(data["runs"]) == set(GROUPS[group]), "cases")
        for name, item in data["runs"].items():
            verify_sample(name, item)


def collect(group, fixtures, objects, local):
    pins = sources()
    require(pins == read(HERE / "sources.json"), "source digests")
    record = dict(**prior.environment(), sources=pins, seed=prior.SEED, group=group)
    if group == "trace":
        ids = details("transfer")[0]
        record.update(ids=ids, traces=[])
        for order in TRACE:
            rows = []
            for plan in order:
                r = observe(fixtures / "transfer", ids, plan)
                print(plan, r["peak_bytes"], flush=True)
                rows.append(r)
            record["traces"].append(rows)
    else:
        record["runs"] = {}
        for name in GROUPS[group]:
            repo = local if name == "speedups" else (fixtures if name in CASES else objects) / name
            record["runs"][name] = run(repo, name)
    record["sha256"] = digest(encoded(record))
    verify(record, group)
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--measure", choices=(*GROUPS, "trace"))
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--fixtures", type=Path)
    parser.add_argument("--objects", type=Path)
    parser.add_argument("--local", type=Path, default=HERE.parents[4])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.verify:
        sample = read(args.verify.resolve())
        verify(sample, sample["group"])
    else:
        if not (args.fixtures and args.objects and args.out) or args.out.exists():
            parser.error("provide --fixtures, --objects and a fresh --out path")
        record = collect(args.measure, args.fixtures.resolve(), args.objects.resolve(), args.local.resolve())
        with args.out.open("xb") as f:
            f.write(encoded(record) + b"\n")
    print("Verified all replies, work, sources and observations.")
