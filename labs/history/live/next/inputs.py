"""Create stress histories and fingerprint replies with independent full recomputation."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from study import (PROJECTS, JOBS, earlier, expected, fingerprints, reference, require,
                   revisions, work)
from edge.generate import CASES, create

ALL = (*CASES, *PROJECTS)


def jobs(name):
    return ("lines",) if name == "transfer" else JOBS


def answers(repo, ids, job):
    return [(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")
            for row in reference(repo, ids, job)]


def calculations(counts):
    totals = dict(memory=[], tree=[])
    starts = reads = 0
    for row in counts:
        starts += 1 + int(row["checks"] > 0)
        reads += 1 + row["trees_read"] + row["checks"]
        totals["memory"].append(dict(git_total=starts,
                                     **{k: row[k] for k in ("paths", "checks", "payload_bytes")}))
        totals["tree"].append(dict(**row, git_total=1, requests_total=reads))
    return totals


def fixture(root, name):
    repo = root / name
    ids = create(repo, name)
    counts = expected(repo, ids)
    size, trees = {"metadata": (3, 2), "directories": (3, 4114), "transfer": (32, 9)}[name]
    for index, row in enumerate(counts):
        require(row["paths"] == size and row["trees_read"] == row["trees_held"] == trees,
                (name, index, "fixture shape"))
        require(row["checks"] == (size if not index or name == "transfer" else 1),
                (name, index, "checks"))
        if name == "transfer":
            require(row["payload_bytes"] == 128 * 2**20, "expected 128 MiB per request")
    truth = {}
    for job in jobs(name):
        outputs = answers(repo, ids, job)
        require(len(set(outputs)) == 8, "all eight replies should differ")
        truth[job] = dict(snapshots=fingerprints(outputs), all=fingerprints([b"".join(outputs)])[0])
    return dict(revisions=ids, counts=counts, truth=truth)


def details(name):
    if name in CASES:
        data = json.loads((HERE / "fixtures.json").read_bytes())[name]
        return data["revisions"], calculations(data["counts"]), data["truth"]
    data = earlier(name)["jobs"]
    baseline = work(name)
    return revisions(name), {p: baseline[p] for p in ("memory", "tree")}, data


def build(root):
    records = {}
    for name in CASES:
        print("Building", name, file=sys.stderr, flush=True)
        records[name] = fixture(root, name)
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="create three bare repos here")
    parser.add_argument("--save", type=Path, help="new independent inventory, omit to check")
    args = parser.parse_args()
    if args.save and args.save.exists():
        parser.error("output exists")
    inventory = build(args.directory)
    if args.save:
        with args.save.open("x", encoding="ascii") as stream:
            print(json.dumps(inventory, sort_keys=True, indent=2), file=stream)
    else:
        require(inventory == json.loads((HERE / "fixtures.json").read_bytes()), "changed fixtures")
    print("Verified commit IDs, file counts, tree reads, work and output digests.")
