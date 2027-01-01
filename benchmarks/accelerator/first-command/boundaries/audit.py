"""Replay native arithmetic with the two input generators isolated."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean
from subprocess import check_output
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from records import replay, CHECKS, EDGE, NAMES, BLOCKS

TITLES = {"grid":"Clipped grid","paired":"Two rounded schedules"}
DIRS = {"grid":"grid-totals","paired":"lattice-sums"}
GROUPS = ("applications","transfer")


def row(data,key,group="transfer",size=None):
    values=[v[key] for (g,_,n),v in data.items() if g==group and (size is None or n==size)]
    assert len(values)==(72 if size is None else 24)
    return values


def section(kind):
    header,tables = replay(kind)
    keys=header["methods"]
    assert len(keys)>=2
    rank=sorted(keys,key=lambda k:sum(row(tables[0],k,"applications")))
    pick,alt=rank[:2]
    path="../../"+DIRS[kind]+"/native/solvers/"+kind+"_"
    def link(k):
        return f"[{k}]({path}{k}.go)"
    times=[mean(row(d,pick))/1000 for d in tables]
    ratios=[sum(row(d,alt))/sum(row(d,pick)) for d in tables]
    sizes=sorted({size for _,_,size in tables[0]})
    assert len(sizes)==3
    total=len(keys)*BLOCKS*144*2
    lines=[f"## {TITLES[kind]}", "",
           f"The selected method was {link(pick)}. Over 72 further inputs it averaged {times[0]:.3f} "
           f"and {times[1]:.3f} µs. The next initial method, {link(alt)}, took "
           f"{ratios[0]:.3f}× and {ratios[1]:.3f}× as long. "
           f"{len(keys)} of {len(NAMES)} candidates passed {CHECKS[kind]+144:,} checks each. "
           f"The two timing passes checked {total:,} answers.", ""]
    if header["errors"]:
        for key,message in sorted(header["errors"].items()):
            assert key in NAMES and key not in keys
            lines.append(f"- {link(key)} first failed at {message}.")
        lines.append("")
    label = "Grid width" if kind=="grid" else "Terms"
    lines += [f"| {label} | Pass | Selected µs | Next µs | Next / selected | Wins / ties / losses | Best µs | Slowest µs |",
              "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for size in sizes:
        for i,table in enumerate(tables,1):
            x=row(table,pick,size=size)
            y=row(table,alt,size=size)
            means=[mean(row(table,key,size=size))/1000 for key in rank]
            w=sum(a<b for a,b in zip(x,y))
            t=sum(a==b for a,b in zip(x,y))
            lines += [f"| {size:,} | {i} | {mean(x)/1000:.3f} | {mean(y)/1000:.3f} | "
                      f"{sum(y)/sum(x):.3f}× | {w} / {t} / {len(x)-w-t} | {min(means):.3f} | {max(means):.3f} |"]
    lines += ["","The columns below give the mean of 72 per-input medians in microseconds. "
              "Only the initial first pass determines the ordering.", "",
              "| Method | Initial first | Initial second | Other first | Other second |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for key in rank:
        fields=" | ".join(f"{mean(row(data,key,group))/1000:.3f}" for group in GROUPS for data in tables)
        lines.append(f"| {link(key)} | {fields} |")
    return "\n".join(lines)+"\n"


def report():
    lines=["# Two operations sharing one boundary calculation", "",
           "[Protocol](PLAN.md) · [Build](build.py) · [Check and measure](records.py) · "
           "[Recorded calls](measurements) · [Selected fourth-degree method](../../lattice-sums/quartic/native/RESULTS.md)", "",
           f"Each method could use the same fourth-degree operation, {EDGE}. "
           "The selected routine for each problem had the lowest sum of medians on 72 initial inputs. "
           "Each row below uses 24 different applications at a fixed size. The fastest and slowest times are "
           "the extremes across the eligible methods at that size. The comparison against the next initial "
           "method counts individual medians. Ratios above one favor the selected routine.", "",
           "The timing includes each calculation on a new typed request. Every answer was checked outside "
           "the timer. The clock excludes JSON input, process launch and printing. Measurements ran on "
           "one Apple Silicon Mac with Go limited to one logical processor. Seven shuffled blocks per input "
           "were run again in reverse order. Small leads may change on another run.", ""]
    for kind in TITLES:
        text=check_output([sys.executable,"-IBS","-bb",str(Path(__file__).resolve()),"section",kind])
        lines.append(text.decode("utf-8"))
    lines += ["## Reproduce the checks", "",
              "The first line verifies the recorded data using Python alone. The rest builds both "
              "sets of Go methods in separate directories and writes new measurements outside the project.", "",
              "~~~sh", "python3 -IBS -bb audit.py verify", 'work=$(mktemp -d)',
              'for op in grid paired', 'do',
              '  python3 -IBS -bb build.py "$op" "$work/$op"',
              '  python3 -IBS -bb records.py "$op" "$work/$op" --dest "$work/logs"',
              'done', "~~~"]
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    ap=ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("section","report","verify"))
    ap.add_argument("kind",nargs="?",choices=TITLES)
    args=ap.parse_args()
    if args.action=="section":
        print(section(args.kind),end="")
    elif args.action=="report":
        print(report(),end="")
    else:
        assert (HERE/"RESULTS.md").read_bytes()==report().encode("utf-8")
        print("Verified paired and grid operation records")
