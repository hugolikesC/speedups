"""Replay the decision, answer and timing evidence for single-call preflight."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from measure import GROUPS, MODES, LAUNCH, NAMES, ROOT, plan, reference, replay
import check_long
import check_short

VERSIONS = ("313","315")
TURNS = (1,2)
MODES_TEXT = {"call":"In memory", "empty":"Launch, empty", "prepared":"Launch, prepared"}


def checks():
    for line in (HERE / "candidate.sha256").read_text(encoding="ascii").splitlines():
        digest, name = line.split()
        path = ROOT / name
        if path.name in ("loops.py","accelerator.py","_loop_plan.py"):
            path = HERE.parent / "release040" / path.name
        assert sha256(path.read_bytes()).hexdigest() == digest, name
    for mode in MODES:
        assert [(g,k,n,seq[::-1]) for g,k,n,seq in reversed(plan(1,mode))] == plan(2,mode)
    results = check_short.check()
    assert (results["checked"],results["used"],results["errors"]) == (4258,610,855)
    return check_long.check()


def collect():
    versions,groups = {},{}
    for turn in TURNS:
        expected = reference(turn)
        for v in VERSIONS:
            version,rows = replay(v,turn,expected)
            assert versions.setdefault(v,version) == version
            for mode in MODES:
                for g in GROUPS if mode == "call" else LAUNCH:
                    for n in ((8,100000) if mode == "call" else (LAUNCH[g],)):
                        batch = {name:rows[mode,g,n,name] for name in NAMES}
                        groups[v,turn,mode,n,g] = batch
                if mode == "call":
                    for n in (8,100000):
                        all_rows = {(group+"/"+key):r for group in GROUPS
                                    for key,r in groups[v,turn,mode,n,group].items()}
                        assert len(all_rows) == 168
                        groups[v,turn,mode,n,"all"] = all_rows
    assert len(groups) == 80
    return versions,groups


def stats(batch,source):
    cost = sum(r["selected"] for r in batch.values())
    base = sum(r[source] for r in batch.values())
    signs = Counter((r[source] > r["selected"])-(r[source] < r["selected"]) for r in batch.values())
    minimum,case = min((r[source]/r["selected"],key) for key,r in batch.items())
    return (base/cost, f"{signs[1]}/{signs[0]}/{signs[-1]}", f"{minimum:.4f}× ({case})",
            (cost-base)/(len(batch)*1000))


def tables(versions,groups):
    page = ["# A fresh engine on small and large calls", "",
            "Both engines are constructed on every sample and process each function once. "
            "Each ratio divides the sum of baseline medians by the sum for the new engine. Each median uses "
            "three shuffled samples. A gain requires at least 1.10× on both passes before rounding against "
            "the stated baseline. The row for all jobs includes all seven collections. "
            "The process tests cover two individual collections only.", "",
            "| Python | Boundary | Size | Collection | Jobs | Short 1 / 2 | 0.39 / new 1 | Pass 2 | Gain | "
            "Plain / new 1 | Pass 2 | Gain |",
            "| --- | --- | ---: | --- | ---: | --- | ---: | ---: | --- | ---: | ---: | --- |"]
    for v in VERSIONS:
        for mode in MODES:
            for n in ((8,100000) if mode == "call" else (8,64)):
                for g in (("all",*GROUPS) if mode == "call" else (k for k,t in LAUNCH.items() if t == n)):
                    first,second = (groups[v,t,mode,n,g] for t in TURNS)
                    rejected = " / ".join(str(sum(r["action"] == "short" for r in batch.values()))
                                          for batch in (first,second))
                    row = f"| {versions[v]} | {MODES_TEXT[mode]} | {n:,} | {g} | {len(first)} | {rejected} |"
                    for base in ("previous","plain"):
                        a,b = stats(first,base)[0],stats(second,base)[0]
                        gain = "Yes" if min(a,b) >= 1.10 else "No"
                        row += f" {a:.4f}× | {b:.4f}× | {gain} |"
                    page.append(row)
    page.extend(["", "## Elapsed time, decisions and losses", "",
                 "Times are averages of the per-job medians in microseconds. Short is a new early exit. "
                 "Unrelated marks functions that both versions exclude using their global names. Read means "
                 "the full planner was attempted. Used counts calls that actually took an arithmetic shortcut. "
                 "The rows marked by action partition the in-memory results. Extra is the mean change in "
                 "microseconds per job from the named baseline. Negative values save time. W/T/L compares "
                 "the new engine with that baseline. Minimum shows the worst individual ratio.", "",
                 "| Python | Pass | Boundary | Size | Group | Jobs | Short | Unrelated | Read | Used | Plain µs | "
                 "0.39 µs | New µs | 0.39 / new | Extra | W/T/L | Minimum | Plain / new | Extra | W/T/L | Minimum |",
                 "| --- | ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: "
                 "| ---: | ---: | --- | --- | ---: | ---: | --- | --- |"])
    for (v,t,mode,n,g),all_rows in sorted(groups.items()):
        parts = {g:all_rows}
        if g == "all":
            for action in ("short","unrelated","read"):
                rows = {k:r for k,r in all_rows.items() if r["action"] == action}
                if rows:
                    parts[action] = rows
        for title,batch in parts.items():
            counts = Counter(r["action"] for r in batch.values())
            used = sum(r["route"] != "original" for r in batch.values())
            row = f"| {versions[v]} | {t} | {MODES_TEXT[mode]} | {n:,} | {title} | {len(batch)} |"
            row += f" {counts['short']} | {counts['unrelated']} | {counts['read']} | {used} |"
            for key in ("plain","previous","selected"):
                row += f" {sum(r[key] for r in batch.values())/(1000*len(batch)):.3f} |"
            for source in ("previous","plain"):
                gain,wins,minimum,extra = stats(batch,source)
                row += f" {gain:.4f}× | {extra:+.3f} | {wins} | {minimum} |"
            page.append(row)
    return "\n".join(page)+"\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("write","verify"))
    args = p.parse_args()
    checks()
    text = tables(*collect())
    path = HERE/"TABLES.md"
    if args.action == "write":
        path.write_text(text,encoding="utf-8")
    else:
        assert path.read_text(encoding="utf-8") == text
    print("Verified 12,096 in-memory calls and 3,456 process launches")
