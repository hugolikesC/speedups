"""Rebuild the matched-origin tables and check independent answers."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and sys.argv[1:] == ["verify"]:
    from runpy import run_path
    run_path(str(HERE.parent / "release043/replay.py"))["replay"](__file__)

sys.path.insert(0, str(HERE))
from measure import ROOT, MODES, NAMES, SIZES, ORIGINS, plan, reference, replay
import check_order

sys.path.insert(0, str(HERE))
import check_repeat
sys.path.insert(0, str(HERE / "transfer"))
import varied_audit
import contrast

VERSIONS = ("313","315")
TURNS = (1,2)
BOUNDARY = dict(call="In memory", empty="Empty", prepared="Prepared")


def checks():
    for line in (HERE / "candidate.sha256").read_text(encoding="ascii").splitlines():
        digest,name = line.split()
        path = ROOT / name
        if path.name == "_loop_plan.py":
            path = HERE.parent / "release042" / path.name
        assert sha256(path.read_bytes()).hexdigest() == digest, name
    for mode in MODES:
        assert [(k,n,o,seq[::-1]) for k,n,o,seq in reversed(plan(1,mode))] == plan(2,mode)
    check_order.isolated()
    check_order.check()


def collect():
    versions,groups = {},{}
    for t in TURNS:
        expected = reference(t)
        for v in VERSIONS:
            version,rows = replay(v,t,expected)
            assert version == versions.setdefault(v,version)
            for mode in MODES:
                for n in (SIZES if mode == "call" else (200000,)):
                    both = {}
                    for o in ORIGINS:
                        batch = {k:rows[mode,n,o,k] for k in NAMES}
                        types = [r["route"] for r in batch.values()]
                        if n == 8:
                            assert types.count("original") == 24
                        elif o == "near":
                            assert types.count("rounded") == 16 and types.count("grid") == 8
                        else:
                            assert types.count("powers") == 24
                        groups[v,mode,n,o,t] = batch
                        both.update({o+"/"+k:r for k,r in batch.items()})
                    groups[v,mode,n,"both",t] = both
    return versions,groups


def mean(batch,method):
    return sum(r[method] for r in batch.values()) / (len(batch)*1000)


def ratio(batch,method):
    return sum(r[method] for r in batch.values()) / sum(r["selected"] for r in batch.values())


def compare(batch,method):
    signs = [(r[method]>r["selected"])-(r[method]<r["selected"]) for r in batch.values()]
    value,key = min((r[method]/r["selected"],k) for k,r in batch.items())
    counts = "/".join(str(signs.count(x)) for x in (1,0,-1))
    return f"{counts} | {value:.4f}× ({key})"


def tables(versions,groups):
    p = ["# First-call cost by starting position", "",
         "Near and distant use the same 24 functions. Both combines all 48 jobs. "
         "The ratio divides the sum of the control medians by the sum of the new medians. "
         "A win requires more than 1.10 on each pass, before rounding. Empty and prepared refer "
         "to bytecode directories for a fresh process. Timing includes all the work from launch through exit there.", "",
         "| Python | Boundary | Size | Origin | Jobs | Plain / new 1 | Plain / new 2 | Win | 0.41 / new 1 | 0.41 / new 2 | Win |",
         "| --- | --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: | --- |"]
    jobs = [(v,mode,n,o) for v in VERSIONS for mode in MODES
            for n in (SIZES if mode == "call" else (200000,)) for o in (*ORIGINS,"both")]
    for v,mode,n,o in jobs:
        batches = [groups[v,mode,n,o,t] for t in TURNS]
        line = f"| {versions[v]} | {BOUNDARY[mode]} | {n:,} | {o} | {len(batches[0])} |"
        for control in ("plain","previous"):
            a,b = (ratio(batch,control) for batch in batches)
            mark = "Yes" if min(a,b)>1.10 else "No"
            line += f" {a:.4f}× | {b:.4f}× | {mark} |"
        p.append(line)
    p += ["","## Time and individual losses","",
          "Time is the mean of per-job medians in microseconds. Change is new minus 0.41 in the same units. "
          "Faster, tied and slower job counts compare the new engine against each control. "
          "The worst job has the lowest control / new ratio. Each job has three shuffled samples per method.", "",
          "| Python | Pass | Boundary | Size | Origin | Plain | 0.41 | New | Change | vs plain | Worst | vs 0.41 | Worst |",
          "| --- | ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |"]
    for v,mode,n,o in jobs:
        for t in TURNS:
            batch = groups[v,mode,n,o,t]
            line = f"| {versions[v]} | {t} | {BOUNDARY[mode]} | {n:,} | {o} |"
            for method in ("plain","previous","selected"):
                line += f" {mean(batch,method):.3f} |"
            change = mean(batch,"selected")-mean(batch,"previous")
            line += f" {change:+.3f} |"
            for control in ("plain","previous"):
                line += f" {compare(batch,control)} |"
            p.append(line)
    return "\n".join(p)+"\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("write","verify"))
    args = p.parse_args()
    checks()
    text = tables(*collect())
    path = HERE / "TABLES.md"
    if args.action == "write":
        path.write_text(text,encoding="utf-8")
    else:
        assert path.read_text(encoding="utf-8") == text
    print("Verified 3,456 calls and 3,456 launches with both origins paired")
    check_repeat.verify(args.action == "write")
    varied_audit.verify(args.action == "write")
    contrast.verify(args.action == "write")
