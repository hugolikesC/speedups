"""Verify complete command measurements and deterministic answer replays."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import schedule as m

SECTIONS = (
    ("D", m.NEW, "main", 1_000_000),
    ("D", m.NEW, "main", 8),
    ("D", m.NEW, "scale", 10_000_000),
    ("A–C", m.DEV, "main", 1_000_000),
    ("A–C", m.DEV, "main", 8),
)


def line(x):
    return json.dumps(x, separators=(",", ":"))


def verified(replay=True):
    expected = m.pin()
    folder = HERE/"measurements"
    jobs, entries, machine = {}, [], None
    assert {p.name for p in folder.glob("*.jsonl")} == {
        f"{g}-{t}.jsonl" for g in m.SIZES for t in [1,2]}
    for group in m.SIZES:
        for turn in (1,2):
            path = folder/f"{group}-{turn}.jsonl"
            data = path.read_bytes()
            entries.append(f"{sha256(data).hexdigest()}  measurements/{path.name}\n")
            stream = iter(data.decode("ascii").splitlines())
            text = next(stream)
            head = json.loads(text)
            assert list(head) == ["group","turn","python","node","system","os","cpu",
                                  "executable","sources"]
            if machine is None:
                machine = {k:head[k] for k in list(head)[2:-1]}
                assert machine["python"] == "3.15.3" and machine["node"] == "v20.20.2"
                assert machine["system"] == "Darwin" and machine["cpu"] == "arm64"
                assert len(bytes.fromhex(machine["executable"])) == 32
            assert text == line(dict(group=group, turn=turn, **machine, sources=expected))
            for name,n,order in m.plan(group,turn):
                text = next(stream)
                row = json.loads(text)
                argument = m.seed(turn,name)
                if replay:
                    start, answer = m.reference(name,argument,n)
                else:
                    start, answer = tuple(row[3]), tuple(row[4])
                    m.checked(start)
                    m.checked(answer)
                elapsed = row[-1]
                assert len(elapsed) == len(order) == 12
                assert all(type(t) is int and t>0 for t in elapsed)
                assert text == line([name,argument,n,start,answer,order,elapsed])
                medians = [median(t for a,t in zip(order,elapsed) if a==k) for k in m.METHODS]
                assert all(type(t) is int for t in medians)
                assert (turn,n,name) not in jobs
                jobs[turn,n,name] = (*medians,min(medians[:2]))
            assert next(stream,None) is None
    assert len(jobs) == 168
    return jobs,"".join(entries),machine


def render(jobs,machine):
    out = ["# First-process comparison", "",
           "Regenerate with [audit.py](audit.py). See the [plan](PLAN.md) and "
           "[records](measurements). Each job has its own seed and three shuffled process "
           "launches per method. Take the median in nanoseconds first. Times below are "
           "averages of those medians in milliseconds. **Best** takes the faster Python "
           "control for each job, and **JSC** is the macOS Stepfile command. "
           "The last two ratios divide sums of per-job medians. Larger than one favors "
           "the candidate.", "",
           f"CPython {machine['python']}, Node {machine['node']}, macOS {machine['os']}, "
           f"{machine['cpu']}. Recorded Stepfile executable SHA-256 "
           f"`{machine['executable']}`.", "",
           "| Set | Ticks | Pass | Ordinary | Specialist | Best | JSC | Node | Best/JSC | Best/Node |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    details = []
    for label,names,group,n in SECTIONS:
        for turn in (1,2):
            batch = {k: jobs[turn,n,k] for k in names}
            totals = [sum(r[i] for r in batch.values()) for i in range(5)]
            ms = " | ".join(f"{totals[i]/len(names)/1e6:.4f}" for i in (0,1,4,2,3))
            ratios = " | ".join(f"{totals[4]/totals[i]:.5f}" for i in (2,3))
            out.append(f"| {label} | {n:,} | {turn} | {ms} | {ratios} |")
            for i,exe in [(3,"Node"),(2,"JSC")]:
                controls = " | ".join(f"{totals[j]/totals[i]:.5f}" for j in (0,1,4))
                wins = sum(r[4]>r[i] for r in batch.values())
                big = sum(r[4]>10*r[i] for r in batch.values())
                loss,k = max((r[i]/r[4],k) for k,r in batch.items())
                details.append(f"| {label} | {n:,} | {turn} | {exe} | {controls} | {wins}/{len(names)} "
                               f"| {big} | {k} {loss:.4f}× |")
    out += ["", "## Ratios, counts and worst case", "",
            "Wins and tenfold gains are against Best. The final column gives the largest "
            "candidate time divided by Best. Values below one mean that every job won.", "",
            "| Set | Ticks | Pass | Engine | Ordinary / engine | Specialist / engine | Best / engine | Wins | Over 10× | Worst engine / Best |",
            "| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |", *details,
            "", "## Wins on both passes", "",
            "| Set | Ticks | Engine | Over 1× | Over 1.10× | Over 10× |",
            "| --- | ---: | --- | ---: | ---: | ---: |"]
    for label,names,group,n in SECTIONS:
        for i,exe in [(3,"Node"),(2,"JSC")]:
            minima = [min(jobs[t,n,k][4]/jobs[t,n,k][i] for t in (1,2)) for k in names]
            counts = " | ".join(str(sum(v>x for v in minima)) for x in (1,1.1,10))
            out.append(f"| {label} | {n:,} | {exe} | {counts} |")
    out += ["", "## Minimum ratio against Best on individual programs", "",
            "Each cell is the lower of the two ratios for that file. Only D has ten-million-step data.", "",
            "| File | Node 8 | JSC 8 | Node 1M | JSC 1M | Node 10M | JSC 10M |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for k in m.NEW+m.DEV:
        path = "transfer" if k in m.NEW else "../programs"
        line = [f"[{k}]({path}/{k}.py)"]
        for n in (8,10**6,10**7):
            for i in (3,2):
                if (1,n,k) in jobs:
                    score = min(jobs[t,n,k][4]/jobs[t,n,k][i] for t in (1,2))
                    line.append(f"{score:.5f}")
                else:
                    line.append("—")
        out.append("| "+" | ".join(line)+" |")
    return "\n".join(out)+"\n"


def main():
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("verify","write","tables"))
    args = parser.parse_args()
    jobs,pins,platform = verified(args.action != "tables")
    for name,s in (("measurements.sha256",pins), ("TABLES.md",render(jobs,platform))):
        path = HERE/name
        if args.action == "write":
            path.write_bytes(s.encode("utf-8"))
        elif path.read_bytes()!=s.encode("utf-8"):
            raise ValueError("mismatch in "+name)
    print("Checked all 2,016 measurements and 168 jobs.")


if __name__ == "__main__":
    main()
