"""Compare the unchanged live Git workers as source size and turnover vary."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from exchange import run
finally:
    sys.path.pop(0)

PLANS = ("memory", "tree")
JOBS = ("lines", "structure")
CASES = {f"{size}k-{width}": (size * 1024, width)
         for size in (4, 128, 1024) for width in (1, 32)}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(raw):
    return sha256(raw).hexdigest()


def unique(items):
    obj = dict(items)
    require(len(obj) == len(items), "duplicate key")
    return obj


def read(path):
    return json.loads(Path(path).read_bytes(), object_pairs_hook=unique)


def sources():
    programs = ["PLAN.md", "measure.py", "inputs.json", "fixtures/make.py",
                "expected/reference.py", "../sources.json"]
    original = read(HERE.parent / "sources.json")
    for file in ("worker.py", "exchange.py", "pipe/reader.py", "trees/trees.py",
                 "../restart/snapshot.py", "../restart/../git_history.py",
                 "../restart/../incremental.py"):
        require(digest((HERE.parent / file).read_bytes()) == original[file], "worker changed")
        programs.append("../" + file)
    return {file: digest((HERE / file).read_bytes()) for file in programs}


def history(root, case):
    from expected.reference import reference
    from fixtures.make import create
    size, width = CASES[case]
    ids = create(root, size, width)
    require(len(ids) == len(set(ids)) == 8, "wrong history")
    answers = reference(root, ids, size, width)
    record = dict(size=size, width=width, revisions=ids, jobs={})
    for job in JOBS:
        lines = answers[job]
        require(len(set(lines)) == len(lines) == 8 and len(set(map(len, lines))) == 1,
                "expected eight distinguishable replies of the same length")
        views = [dict(json.loads(line)) for line in lines]
        require(all(len(view) == 32 for view in views), "wrong number of paths")
        for old, new in zip(views, views[1:]):
            require(set(new) == set(old) and sum(old[k] != new[k] for k in old) == width,
                    "changed answer count")
        record["jobs"][job] = [[len(line), digest(line)] for line in lines]
    return record, answers


def inventory():
    out = {}
    for case in CASES:
        print("checking", case, file=sys.stderr, flush=True)
        with TemporaryDirectory() as folder:
            out[case], _ = history(Path(folder) / "objects", case)
    return out


def work(case, plan):
    size, width = CASES[case]
    tree = lambda name, mode: len(mode) + len(name) + 22
    root_size = sum(tree(f"group_{i:02d}", "40000") for i in range(8))
    group_size = sum(tree(f"module_{i:02d}.py", "100644") for i in range(4))
    stats = []
    objects = 0
    for index in range(8):
        count = width if index else 32
        record = dict(paths=32, checks=count, payload_bytes=count * size)
        if plan == "memory":
            record.update(git_total=2 * (index + 1))
        else:
            dirs = 1 if count == 1 else 8
            objects += count + 1 + dirs + 1
            record.update(git_total=1, trees_held=9, requests_total=objects,
                          trees_read=dirs + 1, tree_bytes=root_size + dirs * group_size)
        stats.append(record)
    return stats


def order(case, job, index):
    if not index:
        return list(PLANS)
    # Both orders within every consecutive pair of measured rounds.
    flip = ((index - 1) % 2) ^ (((index - 1) // 2) % 2)
    flip ^= (list(CASES).index(case) + JOBS.index(job)) % 2
    return list(PLANS[::-1] if flip else PLANS)


def verify(data, rounds=9):
    require(data["digest"] == digest(encode({k: v for k, v in data.items() if k != "digest"})),
            "result checksum")
    require(data["sources"] == sources() == read(HERE / "sources.json"), "source mismatch")
    require(data["schedule"] == list(CASES) and set(data["studies"]) == set(CASES),
            "wrong cases")
    require(all(type(data[k]) is str and data[k] for k in
                ("git", "system", "python", "machine", "implementation")), "metadata")
    inputs = read(HERE / "inputs.json")
    for case in CASES:
        results = data["studies"][case]
        require(set(results) == set(JOBS), "missing job")
        for job in JOBS:
            require(len(results[job]) == rounds, "wrong round count")
            expected = inputs[case]["jobs"][job]
            for i, row in enumerate(results[job]):
                require(row["order"] == order(case, job, i) and set(row["calls"]) == set(PLANS),
                        "method order")
                for plan, observation in row["calls"].items():
                    ns = observation["intervals_ns"]
                    require(len(ns) == 9 and all(type(t) is int and t > 0 for t in ns)
                            and type(observation["total_ns"]) is int
                            and sum(ns) == observation["total_ns"], "invalid timings")
                    require(observation["work"] == digest(encode(work(case, plan))), "wrong work")
                    require(observation["replies"] == digest(encode(expected)), "wrong answers")


def record(replay):
    pins = sources()
    require(pins == read(HERE / "sources.json"), "changed source")
    inputs = read(HERE / "inputs.json")
    result = dict(sources=pins, schedule=list(CASES), python=platform.python_version(),
                  implementation=platform.python_implementation(), machine=platform.machine(),
                  system=platform.system(), git=subprocess.check_output(
                      ["git", "--version"], text=True).strip(), studies={})
    rounds = 1 if replay else 9
    for case in CASES:
        with TemporaryDirectory() as folder:
            root = Path(folder) / "objects"
            desc, answers = history(root, case)
            require(desc == inputs[case], "fixture mismatch")
            jobs = result["studies"][case] = {}
            for job in JOBS:
                rows = jobs[job] = []
                for i in range(rounds):
                    sequence = order(case, job, i)
                    print(case, job, i, *sequence, file=sys.stderr, flush=True)
                    calls = {}
                    for plan in sequence:
                        reply, stats, ticks = run(root, desc["revisions"], job, plan)
                        require(reply == answers[job], "different reply")
                        require(encode(stats) == encode(work(case, plan)), "work mismatch")
                        actual = [[len(r), digest(r)] for r in reply]
                        calls[plan] = dict(intervals_ns=ticks, total_ns=sum(ticks),
                                           work=digest(encode(stats)), replies=digest(encode(actual)))
                    rows.append(dict(order=sequence, calls=calls))
    result["digest"] = digest(encode(result))
    verify(result, rounds)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--inventory", action="store_true")
    actions.add_argument("--measure", type=Path, help="new file for the recording")
    actions.add_argument("--replay", action="store_true", help="check both programs once per case")
    actions.add_argument("--verify", type=Path, help="check a recording without Git")
    args = parser.parse_args()
    if args.verify:
        verify(read(args.verify))
        print("Verified saved results.")
    elif args.inventory:
        print(json.dumps(inventory(), sort_keys=True, indent=2))
    else:
        if args.measure and args.measure.exists():
            parser.error("give an unused recording path")
        data = record(args.replay)
        if args.measure:
            with args.measure.open("xb") as stream:
                stream.write(encode(data) + b"\n")
        print("All fixtures, replies, work and timings verified.")


if __name__ == "__main__":
    main()
