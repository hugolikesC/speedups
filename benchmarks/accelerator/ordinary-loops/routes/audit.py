"""Reconstruct first-use and fallback measurements from the full per-job logs."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import measure
import varied
import check_routes

VERSIONS=("313","315")
PASSES=(1,2)
KINDS={group:check_routes.KINDS for group in check_routes.SECTIONS}
MODES={"call":"In memory","empty":"Launch, empty","prepared":"Launch, saved"}


def total(rows,method):
    return sum(r[method] for r in rows)


def ratio(rows,method="first"):
    return total(rows,"original")/total(rows,method)


def spread(rows,method="first"):
    counts=Counter((r["original"]>r[method])-(r["original"]<r[method]) for r in rows)
    slow=min(rows,key=lambda r:r["original"]/r[method])
    return f'{counts[1]}/{counts[0]}/{counts[-1]}',f'{slow["original"]/slow[method]:.4f}× ({slow["key"]})'


def delta(rows,method="first"):
    return (total(rows,method)-total(rows,"original"))/len(rows)/1000


def collect():
    versions={}
    measured={}
    more={}
    reference=None
    for version in VERSIONS:
        for t in PASSES:
            head,data=measure.replay(version,t)
            old,wide=varied.replay(version,t)
            assert head["version"]==old["version"]==versions.setdefault(version,head["version"])
            if reference is None:
                reference=head["sources"]
            assert head["sources"]==reference
            for (mode,group,key,size),row in data.items():
                measured.setdefault((version,t,mode,group,size),[]).append(dict(row,key=key))
            for (key,length),row in wide.items():
                more.setdefault((version,t,length),[]).append(dict(row,key=key))
    assert len(measured)==72 and len(more)==8
    assert all(len(rows)==24 for rows in (*measured.values(),*more.values()))
    assert all(sha256((check_routes.ROOT/"speedups"/filename).read_bytes()).hexdigest()==digest
               for filename,digest in reference.items())
    for line in (HERE / "candidate.sha256").read_text().splitlines():
        digest, path = line.split()
        assert sha256((check_routes.ROOT / path).read_bytes()).hexdigest() == digest, path
    return versions,measured,more


def tables(versions,measured,more):
    out=["## Two passes on each interpreter","",
        "The time ratio divides the sum of ordinary per-job medians by the sum with a new wrapper. "
        "A ratio above one favors wrapping. A gain requires at least 1.10× on both passes, before rounding. "
        "The two sets contain different applications. Each row covers 24 jobs per pass. "
        "Small, medium and large use size parameters 8, 200,000 and 1,000,000. Actual timetable lengths depend on the input.",
        ""]
    for section in check_routes.SECTIONS:
        out.extend(["### "+("Targeted functions" if section=="applications" else "Alternative spellings"),"",
            "| Python | Boundary | Size | Pass 1 | Pass 2 | Gain | Shortcuts per pass |",
            "| --- | --- | --- | ---: | ---: | --- | ---: |"])
        for version in VERSIONS:
            for mode,title in MODES.items():
                for size in measure.SIZES:
                    rows=[measured[version,t,mode,section,size] for t in PASSES]
                    ratios=[ratio(r) for r in rows]
                    gain="Yes" if min(ratios)>=1.10 else "No"
                    hit=[sum(r["route"]!="original" for r in rr) for rr in rows]
                    out.append(f"| {versions[version]} | {title} | {size} | {ratios[0]:.4f}× | {ratios[1]:.4f}× | {gain} | {hit[0]} / {hit[1]} |")
        out.append("")
    out.extend(["## How much does a failed attempt cost?","",
        "The [wider test](PLAN.md) has 24 previously studied applications. Times are sums of per-application medians in milliseconds. "
        "Extra time is the signed difference from the plain function divided by the job count, in microseconds per call. "
        "Negative numbers mean time saved. Both declined includes only applications for which each version chose the original function. "
        "A plain call, an attempt with 0.36 and an attempt with the new wrapper each start with imports available. "
        "Wins, ties and losses compare the new wrapper against the plain function. The lowest individual ratio identifies the slowest relative case.",
        "",
        "| Python | Pass | Size | Group | Jobs | Plain ms | 0.36 ms | New ms | Plain / new | Old extra µs | New extra µs | W/T/L | Minimum |",
        "| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"])
    for (version,t,n),allrows in sorted(more.items()):
        for kind,rows in (("All",allrows),("Both declined",[r for r in allrows if r["before"]==r["after"]=="original"])):
            w,low=spread(rows)
            times=" | ".join(f"{total(rows,m)/1e6:.4f}" for m in varied.METHODS)
            out.append(f"| {versions[version]} | {t} | {n:,} | {kind} | {len(rows)} | {times} | {ratio(rows):.4f}× | "
                       f"{delta(rows,'previous'):+.2f} | {delta(rows):+.2f} | {w} | {low} |")
    out.extend(["","## All patterns and costs","",
        "Each set includes six examples per pattern. Meetings count timetable overlaps, digits charge for label printing, "
        "walk follows a routing table and price uses a conditional cost. The pattern describes the question, including any declined shortcuts. "
        "Times sum the job medians in milliseconds. Extra time uses the same sign convention as above. "
        "W/T/L counts wins, ties and losses for wrapping. The minimum is the smallest plain-to-wrapper ratio with its job code.",
        ""])
    for section in check_routes.SECTIONS:
        out.extend([f"### {section.capitalize()} by pattern","",
            "| Python | Pass | Boundary | Size | Pattern | Shortcuts | Plain ms | New ms | Ratio | Extra µs | W/T/L | Minimum |",
            "| --- | ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"])
        for version in VERSIONS:
            for mode,title in MODES.items():
                for size in measure.SIZES:
                    for kind in ("All",*KINDS[section]):
                        for t in PASSES:
                            rows=[r for r in measured[version,t,mode,section,size] if kind=="All" or r["kind"]==kind]
                            assert len(rows)==(24 if kind=="All" else 6)
                            hit=sum(r["route"]!="original" for r in rows)
                            w,low=spread(rows)
                            out.append(f"| {versions[version]} | {t} | {title} | {size} | {kind} | {hit} | "
                                       f"{total(rows,'original')/1e6:.4f} | {total(rows,'first')/1e6:.4f} | {ratio(rows):.4f}× | "
                                       f"{delta(rows):+.2f} | {w} | {low} |")
        out.append("")
    return "\n".join(out)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    ap=ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("verify","write"))
    args=ap.parse_args()
    versions,measured,more=collect()
    page=tables(versions,measured,more)
    dest=HERE/"TABLES.md"
    if args.action=="write":
        dest.write_text(page,encoding="utf-8")
    else:
        assert dest.read_text(encoding="utf-8")==page
    print("Checked 6,912 launches and 7,488 calls across",len(measured),"targeted and",len(more),"varied groups")
