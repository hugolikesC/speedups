"""Reconstruct expected answers from the fixture rule and summarize saved clocks."""
import argparse
from copy import deepcopy
from statistics import median

import measure
from measure import HERE, CASES, JOBS, PLANS, digest, encode, read, require


def fixture_answers(case, job):
    """Derive path results algebraically without Git or a Python parser."""
    size, width = CASES[case]
    versions = [0] * 32
    results = []
    for rev in range(8):
        if width == 32:
            versions = [rev] * 32
        else:
            versions[4 * rev] = rev
        snapshot = []
        for i, version in enumerate(versions):
            path = f"group_{i // 4:02d}/module_{i:02d}.py".encode("ascii").hex()
            if job == "lines":
                result = [size, 10 + version, 0]
            else:
                name = f"function_{i:02d}_v{version}"
                result = ["ok", 2, [["FunctionDef", name, 4]]]
            snapshot.append([path, result])
        line = encode(snapshot) + b"\n"
        results.append([len(line), digest(line)])
    return results


def validate(data):
    measure.verify(data)
    require((data["system"], data["machine"], data["python"], data["implementation"], data["git"])
            == ("Darwin", "arm64", "3.13.18", "CPython", "git version 2.56.0"),
            "different publishing environment")
    inputs = read(HERE / "inputs.json")
    for case, (size, width) in CASES.items():
        sample = inputs[case]
        require(sample["size"] == size and sample["width"] == width, "wrong fixture")
        require(len(sample["revisions"]) == len(set(sample["revisions"])) == 8, "commit IDs")
        for job in JOBS:
            require(sample["jobs"][job] == fixture_answers(case, job), "wrong predicted answers")
        work = measure.work(case, "tree")
        require(sum(c["checks"] for c in work) == 32 + 7 * width, "wrong check count")
        require(sum(c["trees_read"] for c in work) == (23 if width == 1 else 72),
                "wrong directory count")
        require(sum(c["payload_bytes"] for c in work) == (32 + 7 * width) * size,
                "wrong byte count")
    for size in (4, 128, 1024):
        require(inputs[f"{size}k-1"]["revisions"][0] == inputs[f"{size}k-32"]["revisions"][0],
                "different initial commit")


def label(case):
    size, width = CASES[case]
    return f"{size // 1024:,} KiB", width


def ms(n):
    return f"{n / 1e6:,.3f}"


def table(headers, rows):
    print("| " + " | ".join(headers) + " |")
    print("|---|" + "---:|" * (len(headers) - 1))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def timings(data, case, job, plan, part=slice(None)):
    return [sum(row["calls"][plan]["intervals_ns"][part])
            for row in data["studies"][case][job][1:]]


def typical(data, case, job):
    a, b = [timings(data, case, job, p) for p in PLANS]
    f, t = median(a), median(b)
    return [*label(case), ms(f), ms(t), f"{f/t:.3f}×", f"{sum(x>y for x,y in zip(a,b))}/8",
            ms(min(b)), ms(max(b))]


def report(data):
    print("# Changing the number and size of file replacements\n")
    print("Each history starts with 32 files. The second column counts replacements "
          "on each of the seven following commits. Memory retains file answers and "
          "launches Git 16 times in all. Tree retains file answers and directory "
          "metadata and uses one Git process. Both return complete JSON and start "
          "cold. Times are milliseconds on an arm64 Mac with CPython 3.13.18 and "
          "Git 2.56.0. See the [plan](PLAN.md), [inputs](inputs.json), "
          "[recordings](results.json) and [reproduction guide](README.md).\n")
    print("We divide medians of eight totals per method, excluding a warmup. "
          "Above one favors tree. Wins count rounds where tree took less time. "
          "The primary comparison is the final row of the counts table.\n")
    for job in JOBS:
        print("## " + ("Counts" if job == "lines" else "Outlines") + "\n")
        table(["Per file", "Changed", "Memory", "Tree", "Memory / tree", "Wins",
               "Tree min", "Tree max"], [typical(data, case, job) for case in CASES])
    print("## Work over eight requests\n")
    print("Source MiB count uncompressed Git blob bodies delivered to either "
          "worker. The directory column counts raw tree bodies retrieved by "
          "tree. Reply bytes include the full JSON from every revision. They "
          "stay constant within a job and size even as the content changes.\n")
    recorded = read(HERE / "inputs.json")
    rows = []
    for case in CASES:
        work = measure.work(case, "tree")
        totals = [sum(r[k] for r in work) for k in ("checks", "trees_read", "payload_bytes")]
        sizes = [sum(s for s, _ in recorded[case]["jobs"][j]) for j in JOBS]
        rows.append([*label(case), totals[0], totals[1], f"{totals[2]/2**20:.4f}",
                     *(f"{v:,}" for v in sizes)])
    table(["Per file", "Changed", "Checks", "Directory reads", "Source MiB",
           "Count bytes", "Outline bytes"], rows)
    print("## First reply and the rest\n")
    print("The first reply includes startup. Later time sums the next seven reply "
          "intervals within a run. Final shutdown appears only in complete totals. "
          "Each entry is a separate median.\n")
    rows = []
    for job in JOBS:
        for case in CASES:
            parts = [ms(median(timings(data, case, job, plan, part)))
                     for part in (slice(0, 1), slice(1, 8)) for plan in PLANS]
            rows.append([*label(case), job, *parts])
    table(["Per file", "Changed", "Job", "Memory first", "Tree first", "Memory later",
           "Tree later"], rows)
    print("## All measured round totals\n")
    print("Each pair is memory / tree in milliseconds, regardless of execution order. "
          "The first method in each round is recorded in the raw data.\n")
    rows = []
    for job in JOBS:
        for case in CASES:
            pairs = zip(*(timings(data, case, job, p) for p in PLANS))
            rows.append([*label(case), job, *(f"{ms(x)} / {ms(y)}" for x, y in pairs)])
    table(["Per file", "Changed", "Job", *map(str, range(1, 9))], rows)
    print("The files are deliberately compressible and contain very little Python "
          "syntax per input byte. These measurements do not establish a crossover "
          "size for another repository.")


def check(data):
    def change(keys, val, reseal=True):
        altered = deepcopy(data)
        d = altered
        for k in keys[:-1]:
            d = d[k]
        d[keys[-1]] = val
        if reseal:
            altered["digest"] = digest(encode({k: v for k, v in altered.items() if k != "digest"}))
        try:
            validate(altered)
        except ValueError:
            return
        raise ValueError(f"accepted a change at {keys}")

    case = "1024k-32"
    row = ["studies", case, "lines", 8]
    obs = row + ["calls", "tree"]
    change(["python"], "0")
    change(["sources", "measure.py"], "0" * 64)
    change(["schedule"], [])
    change(row + ["order"], list(PLANS) * 2)
    change(obs + ["total_ns"], 42, False)
    change(obs + ["intervals_ns", 6], True)
    change(obs + ["total_ns"], 0)
    change(obs + ["work"], "0" * 64)
    change(obs + ["replies"], "0" * 64)
    altered = deepcopy(data)
    altered["studies"][case]["lines"][0].clear()
    require(typical(altered, case, "lines") == typical(data, case, "lines"), "warmup selected")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = read(HERE / "results.json")
    validate(data)
    if args.check:
        check(data)
        print("Verified the recording, 96 analytic answers, warmup exclusion and nine mutations.")
    else:
        report(data)
