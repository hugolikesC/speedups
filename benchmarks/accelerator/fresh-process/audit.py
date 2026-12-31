"""Validate the frozen launch records and render the confirmation report."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
import argparse
import json
import os
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import confirm as plan

DATA = HERE / "measurements"
MODES = plan.MODES
RIVALS = MODES[1:]


def load(path, turn, rerun=False):
    lines = path.read_bytes().splitlines()
    meta = json.loads(lines[0])
    assert meta["turn"] == turn and meta["repetitions"] == plan.REPS
    assert meta["python"].startswith("3.13." if turn == 1 else "3.15.")
    assert meta["machine"] == "arm64" and meta["os"] == "Darwin"
    expected = plan.jobs()[::1 if turn == 1 else -1]
    assert len(expected) == len(lines)-1 == 144
    assert sorted(job["number"] for job in expected) == list(range(144))
    result = {}
    for line, job in zip(lines[1:], expected):
        rec = json.loads(line)
        assert rec["job"] == job
        assert all(re.fullmatch("[0-9a-f]{64}", rec[k]) for k in ("input","answer"))
        num = job["number"]
        assert rec["order"] == "".join(plan.order(num, i, turn) for i in range(5))
        assert Counter(rec["order"]) == {tag:5 for tag in MODES}
        assert len(rec["ns"]) == 45 and all(type(t) is int and 0 < t < 300*10**9 for t in rec["ns"])
        if rerun:
            data, expected_output = plan.fixture(job)
            assert plan.digest(data) == rec["input"] and plan.digest(expected_output) == rec["answer"]
        rec["times"] = plan.row_medians(rec)
        result[num] = rec
    assert len({r["input"] for r in result.values()}) == 144
    return meta, [result[i] for i in range(144)]


def validate(rerun=False):
    plan.verify_new()
    a, x = load(DATA/"one.jsonl", 1, rerun)
    b, y = load(DATA/"two.jsonl", 2)
    for k in ("clock", "binary"):
        assert re.fullmatch("[0-9a-f]{64}", a[k]) and a[k] == b[k]
    for left, right in zip(x, y):
        assert all(left[k] == right[k] for k in ("job","input","answer"))
        for i in range(0, 45, 9):
            assert left["order"][i:i+9] == right["order"][i:i+9][::-1]
    return [(a,x),(b,y)]


def best(times):
    return min(RIVALS, key=times.get)


def ratio(times):
    return times[best(times)]/times["A"]


def stats(rows):
    by_mode = {k: sum(row["times"][k] for row in rows) for k in MODES}
    fixed = best(by_mode)
    oracle = sum(r["times"][best(r["times"])] for r in rows)
    rel = {k:v/by_mode["A"] for k,v in by_mode.items()}
    rates = [ratio(r["times"]) for r in rows]
    return dict(elapsed=by_mode, rel=rel, fixed=fixed, fixed_ratio=rel[fixed],
                oracle=oracle/by_mode["A"], n=len(rows), low=min(rates),
                mid=median(rates), high=max(rates),
                wins=sum(t>1 for t in rates), ties=sum(t==1 for t in rates),
                losses=sum(t<1 for t in rates), ten=sum(t>=10 for t in rates))


def selection(rows, **keys):
    return [r for r in rows if all(r["job"][k]==v for k,v in keys.items())]


def breakdown(rows):
    yield "All",rows
    for k in plan.LABELS:
        yield k, selection(rows,size=k)
    for scope in ("familiar","new"):
        yield scope, selection(rows,phase=scope)
    for kind in plan.FAMILY:
        yield kind, selection(rows,kind=kind)
        yield kind+" new", selection(rows,kind=kind,phase="new")


def compare(rows, m):
    rates = [r["times"][m]/r["times"]["A"] for r in rows]
    return (sum(t>1 for t in rates), sum(t==1 for t in rates),
            sum(t<1 for t in rates), sum(t>=10 for t in rates), min(rates), median(rates),max(rates))


def headline(stats_):
    return f'{stats_["fixed"]} {stats_["fixed_ratio"]:.3f}×'


def table(rows):
    result = [
        "| Jobs | N | P/A | F/A | 0/A | 1/A | Best fixed/A | Best per job/A | Wins | Ties | Losses |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, group in breakdown(rows):
        s=stats(group)
        result.append(f'| {name} | {s["n"]} | '+ "".join(f'{s["rel"][m]:.3f}× | ' for m in "PF01")
                      +f'{headline(s)} | {s["oracle"]:.3f}× | {s["wins"]} | {s["ties"]} | {s["losses"]} |')
    result += ["", "Each row below compares A with a single alternative across all 144 jobs. "
               "The last row instead compares A with the fastest rival median on each job.", "",
               "| Rival | Total ms | Wins | Ties | Losses | ≥10× | Minimum | Median | Maximum |",
               "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    totals=stats(rows)
    for k in RIVALS:
        wins,ties,losses,ten,low,mid,high=compare(rows,k)
        result.append(f'| {k} | {totals["elapsed"][k]/1e6:.2f} | {wins} | {ties} | {losses} | '
                      f'{ten} | {low:.3f}× | {mid:.3f}× | {high:.3f}× |')
    t=totals
    result += [f'| Per job | {t["oracle"]*t["elapsed"]["A"]/1e6:.2f} | {t["wins"]} | {t["ties"]} | '
               f'{t["losses"]} | {t["ten"]} | {t["low"]:.3f}× | {t["mid"]:.3f}× | {t["high"]:.3f}× |',
               "", f'Automatic selection totaled {t["elapsed"]["A"]/1e6:.2f} ms.', ""]
    return result


def details(rows):
    lines=["| # | Set | Family | Job | Size | " + " | ".join(MODES) + " | Best | Ratio |",
           "| ---: | --- | --- | --- | --- |" + " ---: |"*11]
    for r in rows:
        j,t=r["job"],r["times"]
        app=j["app"]
        folder="new" if j["phase"]=="new" else "applications/"+j["kind"]
        lines.append(f'| {j["number"]} | {j["phase"]} | {j["kind"]} | [{app}]({folder}/{app}/README.md) | '
                     f'{j["size"]} | '+ "".join(f"{t[k]/1e6:.3f} | " for k in MODES)
                     + f"{best(t)} | {ratio(t):.3f}× |")
    return lines

def report(passes):
    broad=all(stats(selection(rows,kind=k))["fixed_ratio"] >= 2
              for _,rows in passes for k in plan.FAMILY)
    fresh=all(stats(selection(rows,kind=k,phase="new"))["fixed_ratio"] >= 2
              for _,rows in passes for k in plan.FAMILY)
    every=all(stats(rows)["losses"]==0 for _,rows in passes)
    lines=["# What did automatic selection save from a fresh launch?", "",
           "[Decision record](DECISION.md) · [Proof of freeze](https://github.com/hugolikesC/speedups/commit/20fad94a91421657b8eddb94b0d89c175a25bc92) · "
           "[Familiar applications](applications/) · [New applications](new/) · [Audit](audit.py)", "",
           "The same executable answered each batch with automatic selection or one of six explicit algorithms. "
           "Two Python commands answered the same files. Each pass used 144 distinct inputs, five runs "
           "of every method per input and 6,480 fresh processes. The two passes used the same files in "
           "reverse order, giving 12,960 launches. Every answer was checked byte for byte.", "",
           "## Decisions", "",
           "| Original criterion | Outcome |", "| --- | --- |",
           f'| At least 2× against the best fixed rival for every family in both passes | {"Met" if broad else "Missed"} |',
           f'| Same criterion on new applications alone | {"Met" if fresh else "Missed"} |',
           f'| No losses against the best per-job rival in either pass | {"Met" if every else "Missed"} |', "",
           "## How to read the tables", "",
           "* **A** chooses an algorithm from the incoming data. **0** scans directly. **1** groups or "
           "indexes. **2–5** are further alternatives in the [method table](native/README.md). "
           "**P** is direct Python and **F** is the fixed Python choice for the family from development.",
           "* Each cell in a job table is a median of five complete launches in milliseconds. "
           "Ratios divide rival time by A time, so larger is better for A. The aggregate tables "
           "divide sums of job medians. A win means A took strictly less time. Comparisons use unrounded times.",
           "* The best fixed alternative minimizes total time in that row. The best per-job alternative can change on every file. "
           "Both are chosen after observation. Wins, ties and losses in the first table count comparisons to the per-job best. "
           "Small differences can be measurement noise. Repeated comparisons share a host, runtime and files.",
           "* Input generation, compilation, installation, parent executable startup and checking results are outside the clock. "
           "The child process, input, planning, index construction, output and exit are inside. The operating system may have cached "
           "executables and input. Other work on the Mac may affect these times.", ""]
    for (meta,rows),file in zip(passes,("one","two")):
        lines += [f'## Pass {meta["turn"]} using CPython {meta["python"]}', "",
                  f"[Recorded timings and input fingerprints](measurements/{file}.jsonl)", ""]
        lines += table(rows)
        lines += ["### Largest gains and losses against the fastest rival", "",
                  "| Family | Job | Set | Size | Best rival | Ratio |",
                  "| --- | --- | --- | --- | --- | ---: |"]
        ordered = sorted(rows,key=lambda x:ratio(x["times"]))
        for r in ordered[-3:][::-1]+ordered[:3]:
            j,t=r["job"],r["times"]
            lines.append(f'| {j["kind"]} | {j["app"]} | {j["phase"]} | {j["size"]} | '
                         f'{best(t)} | {ratio(t):.3f}× |')
        lines.append("")
    for meta,rows in passes:
        lines += [f'## All jobs in pass {meta["turn"]}', "",
                  "Complete process medians in milliseconds. The last two columns identify the fastest "
                  "alternative and its ratio to automatic selection.", ""]
        lines += details(rows)+[""]
    return "\n".join(lines)


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("report","verify"))
    p.add_argument("--inputs",action="store_true")
    args=p.parse_args()
    sums=DATA/"timings.sha256"
    records=("one.jsonl","two.jsonl")
    checks="".join(f"{sha256((DATA/f).read_bytes()).hexdigest()}  {f}\n" for f in records)
    assert sums.read_text(encoding="ascii")==checks
    passes=validate(args.inputs)
    rendered=report(passes)
    if args.action=="report":
        print(rendered,end="")
    else:
        assert (HERE/"RESULTS.md").read_bytes()==rendered.encode("utf-8")
        print("Verified both passes and decisions from 12,960 launches.")


if __name__=="__main__":
    main()
