"""Keep all submitted programs and all measured methods in this comparison."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and sys.argv[1:] == ["verify"]:
    from runpy import run_path
    run_path(str(HERE.parent.parent / "release043/replay.py"))["replay"](__file__)

sys.path.insert(0,str(HERE))
import varied
from varied import METHODS, MODES, NAMES, SIZES, plan, reference, replay

VERSIONS = ("313","315")
TURNS = (1,2)
BOUNDARY = dict(call="In memory",empty="Empty",prepared="Prepared")


def collect():
    for mode in MODES:
        assert [(k,n,order[::-1]) for k,n,order in reversed(plan(1,mode))] == plan(2,mode)
    versions,groups = {},{}
    for t in TURNS:
        expected = reference(t)
        for v in VERSIONS:
            version,rows = replay(v,t,expected)
            assert version == versions.setdefault(v,version)
            for mode in MODES:
                for n in (SIZES if mode == "call" else (100000,)):
                    groups[v,mode,n,t] = {key:rows[mode,n,key] for key in NAMES}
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
    p = ["# One call on 24 varied tasks", "",
         "All questions are included. Every ratio divides sums of per-task medians over three shuffled samples. "
         "A value above one favours the current engine. A win requires a ratio above 1.10 on both passes "
         "of the same interpreter, size and boundary, before rounding.", "",
         "| Python | Boundary | Size | Plain / new 1 | Plain / new 2 | Win | 0.39 / new 1 | 0.39 / new 2 | Win | 0.41 / new 1 | 0.41 / new 2 | Win |",
         "| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: | --- |"]
    jobs = [(v,mode,n) for v in VERSIONS for mode in MODES
            for n in (SIZES if mode=="call" else (100000,))]
    for v,mode,n in jobs:
        batches = [groups[v,mode,n,t] for t in TURNS]
        line = f"| {versions[v]} | {BOUNDARY[mode]} | {n:,} |"
        for control in METHODS[:-1]:
            a,b = (ratio(batch,control) for batch in batches)
            mark = "Yes" if min(a,b)>1.10 else "No"
            line += f" {a:.4f}× | {b:.4f}× | {mark} |"
        p.append(line)
    p += ["","## Time, choices and worst individual comparisons","",
          "Time is the mean of job medians in microseconds. The counts are faster, tied and slower "
          "jobs for the new engine, compared with each control. The lowest ratio identifies its worst job. "
          "Both 0.41 and the new engine have to choose the same method on every call.", "",
          "| Python | Pass | Boundary | Size | Plain | 0.39 | 0.41 | New | 0.39 shortcuts | New shortcuts | vs plain | Worst | vs 0.39 | Worst | vs 0.41 | Worst |",
          "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- | ---: | --- |"]
    for v,mode,n in jobs:
        for t in TURNS:
            batch = groups[v,mode,n,t]
            line = f"| {versions[v]} | {t} | {BOUNDARY[mode]} | {n:,} |"
            for method in METHODS:
                line += f" {mean(batch,method):.3f} |"
            for field in ("old_method","route"):
                count = sum(r[field] != "original" for r in batch.values())
                line += f" {count} |"
            for control in METHODS[:-1]:
                line += f" {compare(batch,control)} |"
            p.append(line)
    p += ["","## Per-task results at size 100,000 after imports","",
          "An original decision means the function ran as supplied. Each column gives the "
          "ratio of the plain call median to the new engine median for that program.", "",
          "| Program | 0.39 | New | 3.13 pass 1 | 3.13 pass 2 | 3.15 pass 1 | 3.15 pass 2 |",
          "| --- | --- | --- | ---: | ---: | ---: | ---: |"]
    for name in NAMES:
        rows = [groups[v,"call",100000,t][name] for v in VERSIONS for t in TURNS]
        old = ", ".join(sorted({r["old_method"] for r in rows}))
        new = ", ".join(sorted({r["route"] for r in rows}))
        line = f"| [{name}](applications/{name}/workload.py) | {old} | {new} |"
        for row in rows:
            line += " %.4f× |" % (row["plain"]/row["selected"])
        p.append(line)
    p += ["","## How much did one small job matter?","",
          "This sensitivity check was added after seeing the size-eight difference against 0.39. "
          "In each pass we remove one program at a time and report the lowest remaining ratio. "
          "The three times are medians for the omitted program in microseconds. "
          "The primary comparison above always includes all 24 programs.", "",
          "| Python | Pass | All jobs, 0.39 / new | Omitted | Remaining 23, 0.39 / new | Plain | 0.39 | New |",
          "| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |"]
    for v in VERSIONS:
        for t in TURNS:
            batch = groups[v,"call",8,t]
            value, name = min((ratio({k:r for k,r in batch.items() if k != omit}, "old"), omit)
                              for omit in NAMES)
            r = batch[name]
            p.append(f"| {versions[v]} | {t} | {ratio(batch,'old'):.4f}× | {name} | {value:.4f}× | "
                     f"{r['plain']/1000:.3f} | {r['old']/1000:.3f} | {r['selected']/1000:.3f} |")
    return "\n".join(p)+"\n"


def verify(write=False):
    varied.check()
    text = tables(*collect())
    path = HERE / "TABLES.md"
    if write:
        path.write_text(text,encoding="utf-8")
    else:
        assert path.read_text(encoding="utf-8") == text
    print("Verified 2,304 calls and 2,304 launches on 24 new questions")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("write","verify"))
    verify(parser.parse_args().action == "write")
