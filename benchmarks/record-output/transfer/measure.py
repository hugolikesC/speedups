"""Price complete output with and without stable version IDs."""
from __future__ import annotations

import argparse
import gc
import json
from operator import itemgetter
import os
from pathlib import Path
import platform
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
ROOT = HERE.parents[2]
LIVE = ROOT / "labs/history/live"
sys.path[:0] = [str(STUDY), str(ROOT)]
import compare
from compare import trials as t
from speedups import SnapshotEncoder

VERSIONED = ("FastIDs", "F", "Package")
RAW = ("Direct", "Fast", "Layout", "Discover", "Groups")
METHODS = VERSIONED + RAW
PROJECTS = ("requests", "flask", "pytest", "speedups")
JOBS = ("lines", "structure")
_dump = json.JSONEncoder(separators=(",", ":"), ensure_ascii=True, allow_nan=False,
                         check_circular=False).encode
_checked = json.JSONEncoder(separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode
Tracker = t.module(STUDY, "discovery/discover.py").Tracker
grouped = t.module(STUDY, "plain/plain.py")
winner = t.module(STUDY, "F/candidate.py")
validator = t.module(STUDY, "H/audit.py")


class FastIDs:
    def encode(self, table, values):
        names = sorted(table)
        rows = list(zip(names, map(values.__getitem__, map(table.__getitem__, names))))
        return (_dump(rows) + "\n").encode("ascii")


class Direct:
    def encode(self, snapshot):
        return (_checked(sorted(snapshot.items())) + "\n").encode("ascii")


class Fast:
    def encode(self, snapshot):
        return (_dump(sorted(snapshot.items())) + "\n").encode("ascii")


class Layout:
    """Reorder a full snapshot by the preceding names, without caching any value."""

    def __init__(self):
        self.names = ()
        self.pick = None

    def encode(self, snapshot):
        if len(snapshot) < 2:
            return (_dump(list(snapshot.items())) + "\n").encode("ascii")
        items = None
        if len(snapshot) == len(self.names):
            try:
                items = self.pick(snapshot)
            except KeyError:
                pass
        if items is None:
            self.names = sorted(snapshot)
            self.pick = itemgetter(*self.names)
            items = self.pick(snapshot)
        return (_dump(list(zip(self.names, items))) + "\n").encode("ascii")


class Discover:
    def __init__(self):
        self.track = Tracker()
        self.output = SnapshotEncoder()

    def encode(self, snapshot):
        return self.output.encode(*self.track.prepare(snapshot))


FACTORIES = dict(FastIDs=FastIDs, F=winner.make, Package=SnapshotEncoder, Direct=Direct,
                 Fast=Fast, Layout=Layout, Discover=Discover, Groups=grouped.make)


class Design:
    DIRECT = {"one": None, "two": None}
    BLOCKS = 1


def orders(key):
    mapping = dict(zip(["one", "two", *t.CANDIDATES], METHODS))
    return [[mapping[name] for name in order] for order in t.orderings(Design, key)]


def pins():
    files = ("PLAN.md", "measure.py", "../sources.json", "../choice.json", "../test-313.json",
             "../plain/plain.py", "../discovery/discover.py", "../records/records.py",
             "../../../speedups/snapshots.py", "../../../labs/history/live/sources.json",
             "../../../labs/history/live/results.json", "../../../labs/history/live/counts.json")
    result = {f: t.digest((HERE / f).read_bytes()) for f in files}
    for original, manifest in ((STUDY, t.pins(compare, "test")),
                               (LIVE, t.read(LIVE / "sources.json"))):
        for name, value in manifest.items():
            t.need(t.digest((original / name).read_bytes()) == value, name)
            result[os.path.relpath(original / name, HERE).replace(os.sep, "/")] = value
    return result


def info(sample, plain, expected):
    return dict(input_sha256=compare.signature(sample), raw_sha256=compare.signature(plain),
                output_sha256=t.digest(b"".join(expected)), bytes=sum(map(len, expected)),
                frames=len(sample), rows=sum(len(table) for table, _ in sample))


def raw_inputs(sample):
    return [{name: values[v] for name, v in table.items()} for table, values in sample]


def streams(group, objects=None, local=None):
    if group == "generated":
        original = t.read(STUDY / "test-313.json")
        t.check_header(compare, original, "test")
        for key, sample in t.streams(compare, "test"):
            expected = validator.validate_workload(sample)
            data = original["cases"][key]["info"]
            t.need(compare.signature(sample) == data["input_sha256"]
                   and t.digest(b"".join(expected)) == data["output_sha256"], "generator drift")
            yield key, sample, expected
        return
    builder = t.module(STUDY, "records/records.py").build
    live = t.read(LIVE / "results.json")["runs"]
    for name in PROJECTS:
        repo = local if name == "speedups" else objects / name
        for job in JOBS:
            key = name + "/" + job
            sample, replies = builder(repo, live[name]["revisions"], job)
            t.need(replies == validator.validate(sample), (key, "independent output"))
            t.need([[len(r), t.digest(r)] for r in replies] == live[name]["jobs"][job]["snapshots"],
                   (key, "pinned project answers"))
            yield key, sample, replies


def timed(method, sample, plain):
    build = FACTORIES[method]
    versioned = method in VERSIONED
    source = sample if versioned else plain
    frames = iter(source)
    start = perf_counter_ns()
    encoder = build()
    if versioned:
        first = encoder.encode(*next(frames))
        split = perf_counter_ns()
        result = [first, *(encoder.encode(a, b) for a, b in frames)]
    else:
        first = encoder.encode(next(frames))
        split = perf_counter_ns()
        result = [first, *(encoder.encode(snapshot) for snapshot in frames)]
    del encoder
    return [split - start, perf_counter_ns() - start], result


def verify(data):
    t.need(data["sources"] == pins() == t.read(HERE / "sources.json"), "programs")
    t.need(data["sha256"] == t.fingerprint({k: v for k, v in data.items() if k != "sha256"}),
           "record digest")
    t.need(data["group"] in ("generated", "projects") and data["hash_seed"] == t.HASH_SEED,
           "design")
    if data["group"] == "generated":
        evidence = {key: info(sample, raw_inputs(sample), expected)
                    for key, sample, expected in streams("generated")}
    else:
        live = t.read(LIVE / "results.json")["runs"]
        evidence = {}
        for name in PROJECTS:
            for job in JOBS:
                item = live[name]["jobs"][job]
                spec = data["cases"][name + "/" + job]["info"].copy()
                for k in ("input_sha256", "raw_sha256"):
                    t.need(len(bytes.fromhex(spec[k])) == 32, k)
                spec.update(output_sha256=item["all"][1], bytes=item["all"][0], frames=16,
                            rows=sum(row["paths"] for row in t.read(LIVE / "counts.json")[name]))
                evidence[name + "/" + job] = spec
    t.need(set(evidence) == set(data["cases"]), "cases")
    for key, spec in evidence.items():
        item = data["cases"][key]
        t.need(t.wire(spec) == t.wire(item["info"]), (key, "input or output"))
        for row, order in zip(item["rounds"], orders(key), strict=True):
            t.need(row["order"] == order and set(row["ns"]) == set(METHODS)
                   and row["checked"] == spec["output_sha256"], "trial")
            for early, total in row["ns"].values():
                t.need(type(early) is type(total) is int and 0 < early < total, "clock")


def collect(group, objects, local):
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "set PYTHONHASHSEED=280173")
    t.need(t.locked(compare)["selected"] == "F", "different selection")
    sources = pins()
    t.need(sources == t.read(HERE / "sources.json"), "source digests")
    data = dict(group=group, sources=sources, python=platform.python_version(), machine=platform.machine(),
                implementation=platform.python_implementation(), system=platform.system(),
                hash_seed=t.HASH_SEED, cases={})
    for key, sample, expected in streams(group, objects, local):
        print(key, flush=True)
        plain = raw_inputs(sample)
        spec = info(sample, plain, expected)
        rounds = []
        gc.collect()
        for order in orders(key):
            times = {}
            for name in order:
                gc.collect(0)
                elapsed, observed = timed(name, sample, plain)
                compare.compare(observed, expected, (key, name))
                del observed
                t.need(compare.signature(plain) == spec["raw_sha256"]
                       and compare.signature(sample) == spec["input_sha256"], "input mutation")
                times[name] = elapsed
            rounds.append(dict(order=order, ns=times, checked=spec["output_sha256"]))
        data["cases"][key] = dict(info=spec, rounds=rounds)
    data["sha256"] = t.fingerprint(data)
    verify(data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--generated", action="store_true")
    mode.add_argument("--projects", type=Path, help="parent of external project directories")
    mode.add_argument("--verify", type=Path)
    mode.add_argument("--freeze", action="store_true")
    parser.add_argument("--local", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.freeze:
        print(json.dumps(pins(), sort_keys=True, indent=2))
    elif args.verify:
        verify(t.read(args.verify))
        print("Verified complete stream evidence.")
    else:
        if not args.out or args.out.exists():
            parser.error("select a new --out path")
        t.save(args.out, collect("generated" if args.generated else "projects", args.projects, args.local))
