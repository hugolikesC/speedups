"""Reproduce the published tables from the four unmodified timing files."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and sys.argv[1:] == ["verify"]:
    from runpy import run_path
    run_path(str(HERE.parent / "release043/replay.py"))["replay"](__file__)

sys.path.insert(0, str(HERE))
from measure import ROOT, METHODS, MODES, HUGE, SIZES, NAMES, plan, reference, replay
import check_cases
import check_powers

VERSIONS = ("313","315")
TURNS = (1,2)
BOUNDARY = dict(call="In memory", empty="Empty", prepared="Prepared", huge="Large")


def checks():
    for line in (HERE/"candidate.sha256").read_text(encoding="ascii").splitlines():
        digest,name = line.split()
        path = ROOT / name
        if path.name in ("_loop_plan.py","_loop_powers.py"):
            path = HERE.parent / "release041" / path.name
        assert sha256(path.read_bytes()).hexdigest() == digest, name
    for mode in MODES:
        assert [(k,n,seq[::-1]) for k,n,seq in reversed(plan(1,mode))] == plan(2,mode)
    counts = check_powers.check()
    assert counts == dict(small=1560, large=240, original=1090, powers=710)
    counts = check_cases.check()
    assert counts == dict(checked=4732, powers=149, errors=910, retained=620)


def collect():
    versions,groups = {},{}
    for turn in TURNS:
        expected = reference(turn)
        for v in VERSIONS:
            version,rows = replay(v,turn,expected)
            assert version == versions.setdefault(v,version)
            for mode in MODES:
                for size in ((HUGE,) if mode == "huge" else SIZES):
                    batch = {k:rows[mode,size,k] for k in NAMES}
                    assert all(row["old"] == "original" for row in batch.values())
                    assert all(row["route"] == ("original" if size == 8 else "powers")
                               for row in batch.values())
                    groups[v,mode,size,turn] = batch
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
    p = ["# Power sums on a new call", "",
         "Every row represents all 24 programs. Divide sums of three-sample job medians. "
         "Ratios above one favour the new engine. A win requires a ratio above 1.10 "
         "before rounding on both passes of the same interpreter, size and boundary. "
         "Empty and prepared refer to bytecode directories in separate process launches.", "",
         "| Python | Boundary | Size | Old / new shortcuts | Plain / new 1 | Plain / new 2 | Win | 0.40 / new 1 | 0.40 / new 2 | Win | Specialist / new 1 | Specialist / new 2 | Win |",
         "| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: | --- |"]
    for v in VERSIONS:
        for mode in MODES[:-1]:
            for n in SIZES:
                batches = [groups[v,mode,n,t] for t in TURNS]
                used = sum(r["route"] != "original" for r in batches[0].values())
                line = f"| {versions[v]} | {BOUNDARY[mode]} | {n:,} | 0 / {used} |"
                for control in ("plain","previous","specialist"):
                    a,b = (ratio(batch,control) for batch in batches)
                    mark = "Yes" if min(a,b)>1.10 else "No"
                    line += f" {a:.4f}× | {b:.4f}× | {mark} |"
                p.append(line)
    p += ["","## Absolute costs and individual losses","",
          "All times below are in microseconds, the mean of the 24 per-job medians. "
          "The last six columns give faster, tied and slower job counts for the new engine "
          "and the smallest baseline / new ratio, with the identifier of that job. "
          "Small jobs ran the original function through both engines.", "",
          "| Python | Pass | Boundary | Size | Plain | 0.40 | New | Specialist | vs plain | Worst | vs 0.40 | Worst | vs specialist | Worst |",
          "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- | ---: | --- |"]
    for v in VERSIONS:
        for mode in MODES[:-1]:
            for n in SIZES:
                for t in TURNS:
                    batch = groups[v,mode,n,t]
                    line = f"| {versions[v]} | {t} | {BOUNDARY[mode]} | {n:,} |"
                    for method in METHODS:
                        line += f" {mean(batch,method):.3f} |"
                    for control in ("plain","previous","specialist"):
                        line += f" {compare(batch,control)} |"
                    p.append(line)
    p += ["","## Large jobs after imports","",
          f"At input size {HUGE:,}, compare only the two bounded calculations. "
          "These are mean and maximum job medians in microseconds. "
          "No literal or earlier loop was timed or extrapolated here.", "",
          "| Python | Pass | New mean | New maximum | Specialist mean | Specialist maximum |",
          "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for v in VERSIONS:
        for t in TURNS:
            batch = groups[v,"huge",HUGE,t]
            line = f"| {versions[v]} | {t} |"
            for method in ("selected","specialist"):
                peak,key = max((r[method]/1000,k) for k,r in batch.items())
                line += f" {mean(batch,method):.3f} | {peak:.3f} ({key}) |"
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
    print("Verified 2,304 ordinary-size calls, 576 giant calls and 4,608 launches")
