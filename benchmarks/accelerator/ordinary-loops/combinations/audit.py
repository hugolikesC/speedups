"""Rebuild three first-call comparisons without timing any new calls."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "schedules")]
import check_clocks
import check_series
import time_clocks
from measure import ROOT, GROUPS, NAMES, MODES, LENGTHS, plan, reference, replay

VERSIONS = ("313","315")
TURNS = (1,2)
BOUNDARY = {"call":"In memory", "empty":"Launch, empty", "prepared":"Launch, prepared"}
LABEL = {"applications":"Targeted", "field":"Earlier", "fresh":"New"}
FAMILIES = dict(zip(NAMES, (name for name in check_series.KINDS for _ in range(4)), strict=True))


def checks():
    for line in (HERE / "candidate.sha256").read_text(encoding="ascii").splitlines():
        digest,name = line.split()
        path = ROOT / name
        if path.name in ("loops.py","accelerator.py","_loop_plan.py"):
            path = HERE.parent / "release039" / path.name
        assert sha256(path.read_bytes()).hexdigest() == digest, name
    for mode in MODES:
        assert [(g,k,n,seq[::-1]) for g,k,n,seq in reversed(plan(1,mode))] == plan(2,mode)
    for group,values in (("cases",(500,137,111,128)),("review",(505,108,113,125))):
        counts = check_series.compatibility(group)
        assert tuple(counts[k] for k in ("calls","exceptions","shortcuts","exercised")) == values
        assert counts["calls"] == counts["no_cutoff"]
    totals = check_series.applications("applications")
    assert totals["small"] == 1080 and totals["huge"] == 240 and "huge_declined" not in totals
    assert check_clocks.supplied() == dict(calls=370, distinct=370, eligible=213, huge=182, literal=188)
    check_clocks.randomized()
    path = HERE / "schedules" / "TABLES.md"
    assert path.read_text(encoding="utf-8") == time_clocks.tables(*time_clocks.reports())


def collect():
    versions,groups = {},{}
    expected = {t:reference(t) for t in TURNS}
    for v in VERSIONS:
        for t in TURNS:
            version,rows = replay(v,t,expected[t])
            assert version == versions.setdefault(v,version)
            for group in GROUPS:
                for mode in MODES if group == "applications" else ("call",):
                    for n in LENGTHS[group]:
                        batch = {name:rows[mode,group,n,name] for name in NAMES}
                        groups[v,t,group,mode,n] = batch
                        assert all(r["before"] == "original" for r in batch.values())
                        routes = Counter(r["route"] for r in batch.values())
                        if n <= 64:
                            assert routes == {"original":24}
                        elif group == "applications":
                            assert all(r["route"] == FAMILIES[k] for k,r in batch.items())
                        elif group == "field":
                            assert routes == dict(original=18, **dict.fromkeys(check_series.KINDS,1))
                        else:
                            assert routes == dict(original=16,counters=3,clocks=2,packs=1,changes=1,serials=1)
    assert len(groups) == 40
    return versions, groups


def ratio(batch, base):
    cost = sum(row["selected"] for row in batch.values())
    earlier = sum(row[base] for row in batch.values())
    w = sum(row[base] > row["selected"] for row in batch.values())
    ties = sum(row[base] == row["selected"] for row in batch.values())
    worst,key = min((row[base]/row["selected"],key) for key,row in batch.items())
    return (earlier/cost, f"{w}/{ties}/{len(batch)-w-ties}", f"{worst:.4f}× ({key})",
            (cost-earlier)/(len(batch)*1000))


def tables(versions,groups):
    out = ["# First attempts on six combined calculations", "",
           "Targeted contains four examples per family. Earlier reuses the 24 problems that suggested the "
           "changes. New contains 24 further questions, several chosen for related arithmetic. "
           "Each ratio divides the sum of 24 baseline medians by the sum for newly analysing and calling "
           "the function once. Each median uses three shuffled samples. A gain requires at least 1.10× "
           "before rounding in both passes against the indicated baseline.", "",
           "| Python | Collection | Boundary | Size | Shortcuts | Plain / new 1 | Pass 2 | Gain | 0.38 / new 1 | Pass 2 | Gain |",
           "| --- | --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- |"]
    for (v,t,group,mode,n), first in groups.items():
        if t != 1:
            continue
        second = groups[v,2,group,mode,n]
        used = sum(r["route"] != "original" for r in first.values())
        row = f"| {versions[v]} | {LABEL[group]} | {BOUNDARY[mode]} | {n:,} | {used} |"
        for base in ("plain","previous"):
            a,b = ratio(first,base)[0],ratio(second,base)[0]
            win = "Yes" if min(a,b) >= 1.10 else "No"
            row += f" {a:.4f}× | {b:.4f}× | {win} |"
        out.append(row)
    out.extend(["", "## Which functions qualified?", "",
                "Both passes and both interpreters used the indicated method at the larger size. "
                "All smaller jobs returned to the original function. Version 0.38 ran the original on every input. "
                "The labels are the names returned by the method selector.", "",
                "| Code | Targeted | Earlier | New |", "| --- | --- | --- | --- |"])
    for key in NAMES:
        line = f"| {key} |"
        for group,path in zip(GROUPS,("applications","../field/applications","fresh"),strict=True):
            values = {r[key]["route"] for (_,_,g,_,n),r in groups.items()
                      if g == group and n == LENGTHS[group][1]}
            assert len(values) == 1
            line += f" [{values.pop()}]({path}/{key}/workload.py) |"
        out.append(line)
    out.extend(["", "## Full costs and losses", "",
                "Times sum the per-job medians in milliseconds. Each group begins with all jobs. "
                "Further rows show accepted or declined calls where both exist, or each targeted family. "
                "Extra gives the mean difference in microseconds per job from the indicated control. "
                "Negative values mean a saving. W/T/L counts wins, ties and losses for the new version. "
                "Minimum is the lowest ratio against that baseline, with the code of the program.", "",
                "| Python | Pass | Set | Boundary | Size | Group | Jobs | Plain ms | 0.38 ms | New ms | "
                "Plain / new | Extra µs | W/T/L | Minimum | 0.38 / new | Extra µs | W/T/L | Minimum |",
                "| --- | ---: | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- "
                "| ---: | ---: | --- | --- |"])
    for (v,t,group,mode,n),batch in groups.items():
        parts = {"All":batch}
        for kind in (True,False):
            section = {name:r for name,r in batch.items() if (r["route"] != "original") == kind}
            if 0 < len(section) < len(batch):
                parts["Accepted" if kind else "Declined"] = section
        if group == "applications":
            for family in check_series.KINDS:
                parts[family] = {k:r for k,r in batch.items() if FAMILIES[k] == family}
        for name,part in parts.items():
            line = f"| {versions[v]} | {t} | {LABEL[group]} | {BOUNDARY[mode]} | {n:,} | {name} | {len(part)} |"
            for m in ("plain","previous","selected"):
                line += f" {sum(r[m] for r in part.values())/1e6:.5f} |"
            for control in ("plain","previous"):
                gain,wins,minimum,extra = ratio(part,control)
                line += f" {gain:.4f}× | {extra:+.2f} | {wins} | {minimum} |"
            out.append(line)
    return "\n".join(out)+"\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("write","verify"))
    args = p.parse_args()
    checks()
    text = tables(*collect())
    file = HERE / "TABLES.md"
    if args.action == "write":
        file.write_text(text,encoding="utf-8")
    else:
        assert text == file.read_text(encoding="utf-8")
    print("Verified 3,456 launches, 5,184 in-memory samples and 1,440 schedule timings")
