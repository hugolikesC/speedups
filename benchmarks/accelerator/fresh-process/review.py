"""Recreate the table of development measurements and verify the recorded answers."""
from pathlib import Path
import os
import argparse
import sys
import json
import random
import statistics
from hashlib import sha256

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import develop
import roster

HERE = Path(__file__).resolve().parent


def render(path):
    record = json.loads(path.read_bytes())
    jobs = record["jobs"]
    family = jobs[0]["kind"]
    apps = roster.APPS[family]
    if record["runtime"] == "native":
        methods = ["0", "1", "2", "3", "4", "5"]
    else:
        methods = ["direct", *roster.PYTHON[family]]
    assert apps == [job["app"] for job in jobs]
    times = {m: [] for m in methods}
    lines = [
        f"# {family.title()} development runs", "",
        f"[Raw nanoseconds]({path.name}) · [Source of the inputs](../applications/{family}/) · "
        "[Measurement code](../develop.py)", "",
        f'Runtime {record["runtime"]}. Each job has {jobs[0]["n"]:,} input items and '
        f'{jobs[0]["q"]:,} requests. The table shows median elapsed milliseconds '
        f'over {len(jobs[0]["trials"])} new processes per cell. The last column divides the '
        'first method’s median by the smallest of the other medians. This comparison '
        'uses hindsight and counts every launch through exit.', "",
        "| Job | " + " | ".join(methods) + " | Best alternative | Ratio |",
        "| --- |" + " ---: |" * len(methods) + " --- | ---: |",
    ]
    for index, job in enumerate(jobs):
        assert job["seed"] == 41813+index and job["kind"] == family
        assert all(job[key] == jobs[0][key] for key in ("n", "q"))
        raw, answer = develop.fixture(family, job["app"], job["seed"], job["n"], job["q"])
        assert sha256(raw).hexdigest() == job["input"]
        assert sha256(answer).hexdigest() == job["answer"]
        trials = job["trials"]
        assert trials and len(trials) == len(jobs[0]["trials"])
        for rep, trial in enumerate(trials):
            order = methods.copy()
            random.Random(rep * 33 + job["seed"]).shuffle(order)
            assert list(trial) == order
            assert all(type(t) is int and t > 0 for t in trial.values())
        for m in methods:
            times[m].append(statistics.median(t[m] for t in trials)/1e6)
        winner = min(methods[1:], key=lambda k: times[k][-1])
        ratio = times[methods[0]][-1] / times[winner][-1]
        code = job["app"]
        lines.append(f"| [{code}](../applications/{family}/{code}/README.md) | "
                     + " | ".join(f"{times[m][-1]:.2f}" for m in methods)
                     + f" | {winner} | {ratio:.3f}× |")
    fixed = min(methods[1:], key=lambda k: sum(times[k]))
    fixed_ratio = sum(times[methods[0]])/sum(times[fixed])
    lines.extend(["| Sum | " + " | ".join(f"{sum(times[m]):.2f}" for m in methods)
                  + f" | {fixed} | {fixed_ratio:.3f}× |", "",
                  "The final row compares sums of job medians and picks one fixed alternative "
                  "across all six jobs. Each cell includes file reading, process startup, "
                  "answer generation and output. The parent checked every byte. Each first call "
                  "started without a persistent application cache. System caches could be warm.", "",
                  "These are development measurements on one Apple Silicon computer with other "
                  "project work in progress. They are useful for choosing controls, with no "
                  "claim about an unseen workload or a universal advantage.", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    p.add_argument("records", nargs="+", type=Path)
    args = p.parse_args()
    for item in args.records:
        output = render(item).encode()
        table = item.with_suffix(".md")
        if args.write:
            table.write_bytes(output)
        else:
            assert table.read_bytes() == output
            print("Verified", item.name)
