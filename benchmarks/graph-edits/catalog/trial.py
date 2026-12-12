"""Apply the frozen graph study to four catalogs from public Git histories."""
from __future__ import annotations

import argparse
import base64
import gc
import json
import os
from pathlib import Path
import platform
import re
import sys
from time import perf_counter_ns
import zlib

HERE = Path(__file__).resolve().parent
GRAPH = HERE.parent
ROOT = GRAPH.parent.parent
LIVE = ROOT / "labs" / "history" / "live"
sys.path.insert(0, str(GRAPH.parent))
import sequence_trials as t

compare = t.module(GRAPH, "compare.py")
catalog = t.module(HERE, "catalog.py")
PROJECTS = ("requests", "flask", "pytest", "speedups")
MAX_UNPACKED = 32 * 1024 * 1024


def revisions(name):
    prefix = "" if name == "speedups" else f"transfer/{name}/"
    key = f"../restart/{prefix}revisions.txt"
    raw = (LIVE / key).read_bytes()
    t.need(t.digest(raw) == t.read(LIVE / "sources.json")[key], (name, "revision pin"))
    ids = raw.decode("ascii").splitlines()
    t.need(len(ids) == 16 and all(re.fullmatch("[0-9a-f]{40}", s) for s in ids), "history")
    return ids


def pins():
    algorithms = t.pins(compare)
    t.need(algorithms == t.read(GRAPH / "sources.json"), "graph sources")
    own = ("trial.py", "PLAN.md", "catalog.py", "../sources.json", "../choice.json",
           "../development.json", "../../../labs/history/live/sources.json")
    return {**{"../" + p: h for p, h in algorithms.items()},
            **{p: t.digest((HERE / p).read_bytes()) for p in own}}


def pack(sample):
    initial, _, _, frames = sample
    state = [s.decode("ascii") for s in initial]
    edits = [[[i, s.decode("ascii")] for i, s in frame.items()] for frame in frames]
    raw = t.wire([state, edits])
    t.need(len(raw) <= MAX_UNPACKED, "catalog archive too large")
    return dict(uncompressed_bytes=len(raw), sha256=t.digest(raw),
                data=base64.b64encode(zlib.compress(raw)).decode("ascii"))


def listing(state):
    """Recover the regular-file rows needed by the direct oracle."""
    rows = []
    for group in state:
        for line in group.splitlines():
            name, mode, oid = line.split(b"\t")
            path = bytes.fromhex(name.decode("ascii"))
            t.need(b"\0" not in path and all(p not in (b"", b".", b"..") for p in path.split(b"/")),
                   "invalid path")
            rows.append(mode + b" blob " + oid + b"\t" + path + b"\0")
    return b"".join(rows)


def unpack(archive):
    """Restore the graph, edits and independent answers with no Git access."""
    n = archive["uncompressed_bytes"]
    t.need(type(n) is int and 0 < n <= MAX_UNPACKED
           and len(archive["data"]) <= 2 * n + 256, "archive size")
    inflater = zlib.decompressobj()
    try:
        raw = inflater.decompress(base64.b64decode(archive["data"], validate=True), n + 1)
    except zlib.error as exc:
        raise ValueError("damaged catalog archive") from exc
    t.need(len(raw) == n and inflater.eof and not inflater.unused_data
           and not inflater.unconsumed_tail and t.digest(raw) == archive["sha256"], "archive")
    state, edits = json.loads(raw)
    initial = tuple(s.encode("ascii") for s in state)
    folders = catalog._watchpoints(catalog._files(listing(initial)))
    slots = {folder: i for i, folder in enumerate(folders)}
    nodes, targets = catalog._graph(slots)
    current = list(initial)
    frames, expected = [], []
    t.need(len(edits) == 16 and edits[0] == [], "frames")
    for entries in edits:
        frame = {}
        last = -1
        for i, text in entries:
            t.need(type(i) is int and last < i < len(initial), "edit index")
            last = i
            value = text.encode("ascii")
            t.need(value != current[i], "redundant catalog write")
            current[i] = frame[i] = value
        raw = listing(current)
        t.need(catalog._inputs(catalog._files(raw), slots) == tuple(current), "manifest")
        expected.append(catalog._reference(raw, folders))
        frames.append(frame)
    return (initial, nodes, targets, frames), expected


def evidence(sample, expected, builds):
    initial, nodes, targets, frames = sample
    info = dict(input_sha256=compare.signature(sample),
                output_sha256=t.digest(ascii(expected).encode("ascii")),
                inputs=len(initial), nodes=len(nodes), edges=sum(len(p) for _, p in nodes),
                targets=len(targets), frames=len(frames), writes=sum(map(len, frames)),
                initial_bytes=sum(map(len, initial)),
                edit_bytes=sum(len(v) for frame in frames for v in frame.values()))
    info["calls"] = {p: compare.count(make, sample, expected) for p, make in builds.items()}
    t.need(compare.signature(sample) == info["input_sha256"], "mutated input")
    t.need(info["calls"]["Full"] == len(nodes) * len(frames), "full count")
    return info


def measure(name, repo, builds):
    ids = revisions(name)
    start = perf_counter_ns()
    sample, expected = catalog.build(repo, ids)
    build_ns = perf_counter_ns() - start
    info = evidence(sample, expected, builds)
    rounds = []
    gc.collect()
    for order in t.orderings(compare, name):
        ns = {}
        for p in order:
            gc.collect(0)
            elapsed, outputs = compare.timed(builds[p], sample)
            compare.compare(outputs, expected, (name, p))
            t.need(compare.signature(sample) == info["input_sha256"], (name, p, "mutated input"))
            del outputs
            ns[p] = elapsed
        rounds.append(dict(order=order, ns=ns, checked=info["output_sha256"]))
    return dict(ids=ids, build_ns=build_ns, info=info, rounds=rounds, archive=pack(sample))


def verify(data):
    t.need(t.fingerprint({k: v for k, v in data.items() if k != "sha256"}) == data["sha256"],
           "record integrity")
    t.need(data["stage"] == "catalog" and data["hash_seed"] == t.HASH_SEED
           and set(data["cases"]) == set(PROJECTS), "design")
    t.need(data["sources"] == pins(), "sources")
    t.need(t.wire(data["choice"]) == t.wire(t.locked(compare)), "selection")
    for key in ("python", "implementation", "system", "machine"):
        t.need(type(data[key]) is str and data[key], "environment")
    builds = t.factories(compare)
    for name in PROJECTS:
        case = data["cases"][name]
        t.need(case["ids"] == revisions(name), (name, "revisions"))
        t.need(type(case["build_ns"]) is int and case["build_ns"] > 0, (name, "build time"))
        sample, expected = unpack(case["archive"])
        info = evidence(sample, expected, builds)
        t.check_case(compare, name, case, info)
        # Counting wrappers can change callback identities. Replay the originals too.
        initial, nodes, targets, frames = sample
        for p, build in builds.items():
            obj = build(initial, nodes, targets)
            outputs = [obj.apply(edits) for edits in frames]
            del obj
            compare.compare(outputs, expected, (name, p, "replay"))
            t.need(compare.signature(sample) == info["input_sha256"], "mutated replay input")
            del outputs
    return data


def collect(projects, local):
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "set PYTHONHASHSEED=280173 and enable environment variables")
    data = dict(stage="catalog", hash_seed=t.HASH_SEED, sources=pins(), choice=t.locked(compare),
                python=platform.python_version(), implementation=platform.python_implementation(),
                machine=platform.machine(), system=platform.system(), cases={})
    builds = t.factories(compare)
    for name in PROJECTS:
        print("catalog", name, file=sys.stderr, flush=True)
        repo = local if name == "speedups" else projects / name
        data["cases"][name] = measure(name, repo, builds)
    data["sha256"] = t.fingerprint(data)
    return verify(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--projects", type=Path, help="directory containing requests, flask and pytest")
    parser.add_argument("--local", type=Path, default=ROOT, help="local speedups checkout")
    args = parser.parse_args()
    if args.verify is not None:
        verify(t.read(args.verify))
    else:
        if not args.projects or args.out.exists():
            parser.error("pass --projects and a new --out file")
        t.save(args.out, collect(args.projects.resolve(), args.local.resolve()))
    print("Verified four catalog streams, the frozen choice, work, outputs and clocks.")
