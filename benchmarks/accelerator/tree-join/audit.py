"""Check the complete trial and rebuild tables without measuring anything."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from statistics import median
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import confirm
import develop

MODES = confirm.MODES
FOLDERS = ("new", "applications", "fanout")
NAMES = {"new": "Reserved", "applications": "Familiar", "fanout": "Controlled"}
M = ROOT/"measurements"


def fingerprint(h):
    return isinstance(h, str) and re.fullmatch("[0-9a-f]{64}", h) is not None


def load(turn, inputs=False):
    lines = (M/f"join-{turn}.jsonl").read_bytes().splitlines()
    meta = json.loads(lines[0])
    specs = list(confirm.specs())
    assert meta["turn"] == turn and meta["reserved"] == confirm.MANIFEST
    assert fingerprint(meta["binary"]) and fingerprint(meta["clock"])
    assert meta["python"].startswith({1:"3.13.",2:"3.15."}[turn])
    assert meta["system"]=="Darwin" and meta["arch"]=="arm64"
    assert len(lines) == len(specs)+1 == 152
    jobs = {}
    for index, line in zip(confirm.schedule(turn), lines[1:]):
        record = json.loads(line)
        info, seq, ns = (record[k] for k in ("job","sequence","ns"))
        assert info["number"] == index and index not in jobs
        assert tuple(info[k] for k in ("folder","name","n","seed")) == specs[index]
        assert 1 <= len(info["rows"]) <= 12 and all(type(x) is int and 0<=x<=32768 for x in info["rows"])
        assert 0<=info["groups"]<=info["rows"][0] and info["matches"]>=info["groups"]
        assert fingerprint(info["source"]) and fingerprint(info["answer"])
        assert seq == confirm.order(index,turn) and Counter(seq)==Counter(MODES*5)
        assert all(set(seq[pos:pos+5])==set(MODES) for pos in range(0,25,5))
        assert len(ns)==25 and all(type(x) is int and x>0 for x in ns)
        record["t"] = {m:median(x for x,k in zip(ns,seq) if k==m) for m in MODES}
        if inputs:
            assert confirm.build(specs[index], index)[0] == info, (turn,index)
        jobs[index] = record
    return meta,[jobs[i] for i in range(len(specs))]


def choose(rows, folder, n=None):
    return [r for r in rows if r["job"]["folder"]==folder and (n is None or r["job"]["n"]==n)]


def stats(rows, control="E", test="C"):
    a = sum(r["t"][control] for r in rows)
    b = sum(r["t"][test] for r in rows)
    ratios = [r["t"][control]/r["t"][test] for r in rows]
    wins = sum(x>1 for x in ratios)
    ties = ratios.count(1)
    return (a/b, wins, ties, len(ratios)-wins-ties, min(ratios), max(ratios))


def passed(rows):
    subset = choose(rows,"new")
    whole = stats(subset)
    return (whole[0]>=2 and whole[4]>=1/1.10 and
            all(stats(choose(subset,"new",size))[0]>=2 for size in confirm.SIZES))


def series(rows):
    for folder in FOLDERS:
        group = choose(rows,folder)
        assert len(group)==(7 if folder=="fanout" else 72)
        yield NAMES[folder], "All", group
        if folder!="fanout":
            for size in confirm.SIZES:
                yield NAMES[folder], size, choose(group,folder,size)


def table(rows, turn):
    lines = []
    for key, size, group in series(rows):
        ratio,w,t,l,lo,hi = stats(group)
        notes = [f"{stats(group,k)[0]:.3f}×" for k in "PSQ"]
        lines.append(f"| {turn} | {key} | {size} | {len(group)} | {ratio:.3f}× | "
                     f"{w} / {t} / {l} | {lo:.3f}× | {hi:.3f}× | " + " | ".join(notes) + " |")
    return lines


def trials(inputs=False):
    assert confirm.seal(ROOT/"new")==confirm.MANIFEST
    meta, a = load(1, inputs)
    other, b = load(2)
    for key in ("clock", "binary", "reserved", "arch", "system"):
        assert meta[key] == other[key]
    dev = (M/"development.jsonl").read_bytes().splitlines()
    assert len(dev)==73 and meta["binary"]==json.loads(dev[0])["binary"]
    for i, (raw, spec) in enumerate(zip(dev[1:],develop.specs())):
        row = json.loads(raw)
        assert tuple(row[:3])==spec
        assert len(row[6])==75 and all(type(t) is int and t>0 for t in row[6])
        assert Counter(develop.order(i))==Counter(develop.methods()*3)
        assert all(fingerprint(v) for v in row[3:5])
    assert confirm.schedule(1)==confirm.schedule(2)[::-1]
    for x,y in zip(a,b):
        assert x["job"]==y["job"] and x["sequence"]==y["sequence"][::-1]
    return (meta,other), (a,b)


def report(inputs=False):
    meta, rounds = trials(inputs)
    primary = [stats(choose(rs,"new")) for rs in rounds]
    status = "met" if all(map(passed, rounds)) else "missed"
    lines = ["# Does skipping the matches help on the very first command?", "",
             "[Frozen study plan](PLAN.md) · [Pass one](measurements/join-1.jsonl) · "
             "[Pass two](measurements/join-2.jsonl) · [Verification](audit.py)", "",
             f"On the 72 reserved jobs the indexed enumerator took **{primary[0][0]:.3f}×** and "
             f"**{primary[1][0]:.3f}×** the total time of the compiled reduction. "
             f"The reduction won {primary[0][1]} and {primary[1][1]} of the 72 comparisons. "
             f"The study {status} the full twofold target. The target also requires a twofold "
             "gain in each size and no job more than 10% slower in either pass. A loss on one "
             "size or a single slow case can rule it out.", "",
             "Each pass covers 151 files with five methods and five launches per method. "
             "In all 7,550 child processes the full output matched the reference bytes. The "
             "second pass reversed both file and method order. It used a different Python "
             "runtime too, so this is a sensitivity check and cannot isolate order effects. "
             "The numbers refer to one Apple Silicon Mac. Workload preparation, compilation "
             "and converting existing records to JT01 are outside the clock. The timer "
             "includes child launch, loading, planning, writing the full answer and exit. "
             "System caches may be warm. No training or persistent application cache is used.", "",
             "## The five commands", "",
             "* C runs the [compiled reduction](native/CR/candidate.rs).",
             "* E runs the [indexed enumerator](native/enumerate.rs) in the same executable. "
             "It drops impossible branches and visits every remaining complete match.",
             "* P runs the [exact Python reduction](python/BD/candidate.py).",
             "* S runs the [rewritten SQLite query](sql/BO/candidate.py).",
             "* Q runs the [direct SQL join](sql/BJ/candidate.py).",
             "", "Both SQL commands include Python startup, new database creation and inserts. "
             "They measure a new job from the same file. The comparison cannot estimate "
             "latency on a database that is already loaded or indexed.", "",
             "## Whole-command results", "",
             "Divide each baseline’s sum of file medians by the sum for C. A value above one "
             "favors C. Wins, ties, losses and extremes compare C with E. The seven controlled "
             "examples are never pooled with the application results.", "",
             "| Pass | Set | Size | Files | E/C | W / T / L | Min E/C | Max E/C | P/C | S/C | Q/C |",
             "| ---: | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |"]
    for turn,rows in enumerate(rounds,1):
        lines += table(rows,turn)
    lines.extend(["", "## What happens when there are many matches?", "",
           "The same four child tables each contribute d matching choices per root. "
           "The input contains 1 + 4d rows. The result represents d⁴ complete selections. "
           "C, P and S can multiply four counts and four sums. E and Q account for every "
           "selection individually. A one-row output does not imply equal work. This "
           "synthetic case isolates a mechanism and says nothing about how often it occurs.", "",
           "| Pass | d | Rows | Matches | C ms | E ms | P ms | S ms | Q ms | E/C | Q/S |",
           "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for turn,rows in enumerate(rounds,1):
        for r in choose(rows,"fanout"):
            job,t=r["job"],r["t"]
            lines.append(f'| {turn} | {job["n"]} | {sum(job["rows"])} | {job["matches"]:,} | '
                         + "".join(f"{t[m]/1e6:.3f} | " for m in MODES)
                         + f'{t["E"]/t["C"]:.3f}× | {t["Q"]/t["S"]:.3f}× |')
    lines.extend(["", "## Build fingerprints", "",
                  f'Compiled program SHA-256 `{meta[0]["binary"]}`',
                  "", f'Process timer SHA-256 `{meta[0]["clock"]}`', ""])
    for turn,m in enumerate(meta,1):
        lines.append(f'* Pass {turn} used CPython {m["python"]} and SQLite {m["sqlite"]}.')
    lines.extend(["","## Application medians", "",
                  "Times are in milliseconds. The generator size need not equal its row count. "
                  "The listed count of matches includes duplicates. Each link describes the job.", ""])
    for turn,rows in enumerate(rounds,1):
        lines.extend([f"### Pass {turn}","",
                      "| Set | Job | Size | Rows | Matches | Groups | C | E | P | S | Q | E/C | Q/S |",
                      "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for f in ("new","applications"):
            for r in choose(rows,f):
                j,t = r["job"],r["t"]
                name = j["name"]
                lines.append(f'| {NAMES[f]} | [{name}]({f}/{name}/README.md) | {j["n"]} | '
                             f'{sum(j["rows"])} | {j["matches"]} | {j["groups"]} | '
                             + "".join(f"{t[m]/1e6:.3f} | " for m in MODES)
                             + f'{t["E"]/t["C"]:.3f}× | {t["Q"]/t["S"]:.3f}× |')
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("verify","report"))
    parser.add_argument("--inputs", action="store_true")
    args = parser.parse_args()
    out = report(args.inputs)
    if args.mode=="verify":
        assert out.encode()==(ROOT/"RESULTS.md").read_bytes()
        print("Verified 7,550 launches, the development schedule and the reserved manifest.")
    else:
        print(out,end="")
