"""First function calls on the same inputs, with an indexed last-table shortcut."""
import argparse
from collections import defaultdict
import importlib.util
import json
from pathlib import Path
import platform
import random
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import confirm
import reference as ref

EXPERTS = {"D":"AN","G":"AS","R":"AY","V":"BD","AA":"BH","AE":"BJ","AM":"BO","AN":"BP","AS":"BQ","AY":"BT","BD":"BU","BH":"BW","BJ":"BY","BO":"CI","BP":"CJ","BQ":"CO","BT":"CR","BU":"D","BW":"G","BY":"R","CI":"V","CJ":"AA","CO":"AE","CR":"AM"}
ASSIGNED = {app: code for code,app in EXPERTS.items()}


def specialist(code):
    if code not in EXPERTS:
        raise ValueError(code)
    filename = HERE/"specialists"/code/"specialist.py"
    spec = importlib.util.spec_from_file_location("specific_" + code, filename)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod.solve


def indexed(tables, edges, group):
    """Enumerate viable partial joins. Summarize the last table once per key."""
    if not all(tables):
        return ()
    groups = defaultdict(lambda:[0,0])
    if len(tables)==1:
        for row in tables[0]:
            g = groups[row[group]]
            g[0] += 1
            g[1] += row[0]
    else:
        last = len(tables)-1
        indices = [{} for _ in tables]
        children = [[] for _ in tables]
        for i,(p,a,b) in enumerate(edges,1):
            children[p].append((a,indices[i]))
        lp, la, lb = edges[-1]
        final = indices[-1]
        for row in tables[-1]:
            key = row[lb]
            count,total = final.get(key,(0,0))
            final[key] = (count+1,total+row[0])
        for i in range(last-1,0,-1):
            output = edges[i-1][2]
            mapping = indices[i]
            depend = children[i]
            for row in tables[i]:
                if all(row[a] in branch for a,branch in depend):
                    mapping.setdefault(row[output],[]).append(row)
            if not mapping:
                return ()
        chosen = [None]*len(tables)

        def add(i, number, acc):
            if i == last:
                n, s = final[chosen[lp][la]]
                acc[0] += n
                acc[1] += s*number
            else:
                p,a,_ = edges[i-1]
                for row in indices[i][chosen[p][a]]:
                    chosen[i] = row
                    add(i+1, number*row[0], acc)
        for row in tables[0]:
            if all(row[a] in branch for a,branch in children[0]):
                chosen[0] = row
                add(1, row[0], groups[row[group]])
        # Discard the recursive function's reference to itself and the input.
        del add
    return tuple((label,count,total) for label,(count,total) in sorted(groups.items()))


def order(i,turn):
    folder = list(confirm.specs())[i][0]
    methods = "GIX" if folder=="applications" else "GI"
    rng = random.Random(88375023+i)
    full = []
    for _ in range(7):
        tags = list(methods)
        rng.shuffle(tags)
        full.extend(tags)
    return "".join(full if turn==1 else full[::-1])


def proof():
    import check
    for name, args in check.cases(True):
        assert indexed(*args)==ref.brute(*args),name
    print("Verified partial join on 642 small cases.")


def measure(opts):
    general = ref.load("python","BD").solve
    special = {n:specialist(k) for n,k in ASSIGNED.items()}
    specs = list(confirm.specs())
    with opts.dest.open("x", encoding="ascii") as out:
        print(json.dumps(dict(turn=opts.turn,python=platform.python_version())),file=out,flush=True)
        for step,i in enumerate(confirm.schedule(opts.turn),1):
            case = specs[i]
            args = confirm.make(case)
            expected = ref.oracle(*args)[0]
            functions = {"G": general,"I": indexed}
            if case[0]=="applications":
                functions["X"] = special[case[1]]
            seq = order(i,opts.turn)
            timings = []
            for m in seq:
                fn = functions[m]
                start = perf_counter_ns()
                result = fn(*args)
                ns = perf_counter_ns()-start
                assert ns>0 and result==expected, (case, m)
                ref.answer_types(result)
                timings.append(ns)
                del result
            assert args==confirm.make(case)
            record = dict(number=i,source=confirm.digest(confirm.wire.pack(*args)),
                          answer=confirm.digest(confirm.wire.encode(expected)),seq=seq,ns=timings)
            print(json.dumps(record,separators=(",",":")),file=out,flush=True)
            print(step,i,case[0],case[1],case[2],flush=True)


def records():
    import audit
    results = []
    for turn in (1,2):
        meta, trials = audit.load(turn)
        lines = (HERE/"measurements"/f"memory-{turn}.jsonl").read_bytes().splitlines()
        assert len(lines)==152 and json.loads(lines[0])==dict(turn=turn,python=meta["python"])
        rows = []
        for n,line in zip(confirm.schedule(turn),lines[1:]):
            record = json.loads(line)
            job = trials[n]["job"]
            assert record["number"]==n and record["source"]==job["source"] and record["answer"]==job["answer"]
            sequence = order(n,turn)
            assert record["seq"]==sequence and len(record["ns"])==len(sequence)
            assert all(type(ns) is int and ns>0 for ns in record["ns"])
            times = {m:median(t for k,t in zip(sequence,record["ns"]) if k==m) for m in set(sequence)}
            rows.append(dict(job=job,t=times))
        results.append(sorted(rows,key=lambda r:r["job"]["number"]))
    return results


def report():
    import audit
    rounds = records()
    lines = ["# What if Python already has all the rows?", "",
             "The [main comparison](RESULTS.md) times full commands. This additional test uses "
             "exactly the same files and reference answers. It keeps data as Python tuples and "
             "times only each function call through the complete returned tuple. Setup inside "
             "the function counts. Imports, preparing tuples, checking results and disposing "
             "of the answer do not. Each call starts with no prepared tables or retained query "
             "state, but the interpreter and data may be warm. This supplemental comparison "
             "was designed after seeing early command results.", "",
             "[Code and schema assignments](in_memory.py) · [First readings](measurements/memory-1.jsonl) · "
             "[Reverse readings](measurements/memory-2.jsonl)", "",
             "* G is the [general Python method](python/BD/candidate.py) selected on familiar jobs.",
             "* I indexes the tables, removes rows whose subtrees cannot match and aggregates "
             "the last table by key. It enumerates viable combinations up to that table. This "
             "shortcut already eliminates a potentially large factor from full enumeration.",
             "* X is a hand-written specialist for the fixed structure of one familiar "
             "application. Each must accept arbitrary rows with the stated schema. There is "
             "no special solver assigned to the reserved jobs or the controlled series.", "",
             "Seven rounds in shuffled blocks are followed by a second pass in reverse order "
             "on CPython 3.15 after 3.13. Each comparison divides the rival’s sum of file "
             "medians by G’s sum. Wins and extremes refer to G against the named rival. "
             "The all-sizes row for the controlled examples is dominated by large match counts.", "",
             "| Pass | Set | Size | Rival | Files | Ratio | W / T / L | Minimum | Maximum |",
             "| ---: | --- | ---: | --- | ---: | ---: | --- | ---: | ---: |"]
    for turn, rows in enumerate(rounds,1):
        for label,size,group in audit.series(rows):
            for k in ("IX" if "X" in group[0]["t"] else "I"):
                ratio,w,t,l,lo,hi = audit.stats(group,k,"G")
                lines.append(f"| {turn} | {label} | {size} | {k} | {len(group)} | {ratio:.3f}× | "
                             f"{w} / {t} / {l} | {lo:.3f}× | {hi:.3f}× |")
    for turn, rows in enumerate(rounds,1):
        lines.extend(["", f"## Pass {turn} medians in microseconds", "",
                      "| Set | Application | Size | G | I | Specialist | X |",
                      "| --- | --- | ---: | ---: | ---: | --- | ---: |"])
        for row in rows:
            j,t = row["job"],row["t"]
            expert, label, us = "","—","—"
            if "X" in t:
                expert = ASSIGNED[j["name"]]
                label = f"[{expert}](specialists/{expert}/README.md)"
                us = f'{t["X"]/1000:.3f}'
            lines.append(f'| {audit.NAMES[j["folder"]]} | {j["name"]} | {j["n"]} | '
                         f'{t["G"]/1000:.3f} | {t["I"]/1000:.3f} | {label} | {us} |')
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd",required=True)
    r = sub.add_parser("run")
    r.add_argument("turn", type=int, choices=(1,2))
    r.add_argument("dest",type=Path)
    sub.add_parser("check")
    sub.add_parser("verify")
    sub.add_parser("report")
    opts = p.parse_args()
    if opts.cmd=="run":
        measure(opts)
    elif opts.cmd=="check":
        proof()
    elif opts.cmd=="report":
        print(report(),end="")
    else:
        assert report().encode()==(HERE/"FUNCTIONS.md").read_bytes()
        print("Verified both passes of 5,236 function calls.")
