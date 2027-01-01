"""Verify inputs, method order, timings and the choice used in the release."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import measure as m
from selection import code,ranking,sums,TARGET


def compare():
    pages=["# Whole rankings and timer resolution","",
        "[Plans](PLAN.md) · [Structure and command plan](WHOLE.md) · [Resolution check](RESOLUTION.md) · "
        "[First readings](measurements) · [64-call readings](precision/measurements)","",
        "Every time below sums per-input medians in microseconds, divided by the calls in a sample. "
        "Smaller is better. The four times in each table use the same implementation. Initial sets determined "
        "the choice in the first pass with one call per sample. Transfer results never change it. "
        "In the comparison with the fastest method on the whole transfer set, the counts of individual wins, "
        "ties and losses favor the selected method.",""]
    total=zeros=flat=0
    titles={"poly":"Polynomial reader","rate":"Conditional prices","split":"Structure"}
    for key in m.SECTIONS:
        rows=m.corpus(key)
        counts=Counter(row["Group"] for row in rows)
        method=None
        pages.extend(["## "+titles[key],"",
            f"There were {counts['check']:,} additional checks, {counts['applications']} initial inputs and "
            f"{counts['transfer']} transfer inputs. All 24 methods passed.",""])
        for series in (False,True):
            data=[]
            q=64 if series else 1
            for turn in (1,2):
                meta,both=m.replay(key,rows,turn,series)
                assert not meta["errors"] and meta["methods"]==list(m.NAMES)
                assert meta["version"]=="go1.27.5" and meta["platform"]=="darwin/arm64"
                if turn==1:
                    first=meta
                else:
                    assert dict(meta,turn=1)==first
                data.extend((both["applications"],both["transfer"]))
                folder=HERE/"precision" if series else HERE
                raw=(folder/"measurements"/f"{key}-{turn}.jsonl").read_bytes().splitlines()
                for item in raw[1:]:
                    _,_,times=json.loads(item)
                    total+=len(times)*q
                    if not series:
                        zeros+=times.count(0)
                    else:
                        assert min(times)>0
                if not series:
                    flat+=sum(t==0 for group in both.values() for row in group.values() for t in row.values())
            if not series:
                method=ranking(data[0])[0]
                assert (TARGET/(key+".go")).read_text()==code(key,method)
            totals=[sums(d) for d in data]
            ranks=[ranking(d) for d in data]
            pages.extend([f"### {q} call"+("s" if series else "")+" per sample","",
                f"First and second on the initial first pass were {ranks[0][0]} and {ranks[0][1]}. "
                f"The original choice remains {method}.","",
                "| Transfer pass | Selected | Rank | Fastest | Selected / fastest | Wins / ties / losses |",
                "| ---: | --- | ---: | --- | ---: | ---: |"])
            for t,i in enumerate((1,3),1):
                top=ranks[i][0]
                ratio=totals[i][method]/totals[i][top]
                wins=Counter((v[method]<v[top])-(v[method]>v[top]) for v in data[i].values())
                pages.append(f"| {t} | {method} | {ranks[i].index(method)+1} | {top} | {ratio:.4f}× | "
                             f"{wins[1]} / {wins[0]} / {wins[-1]} |")
            pages.extend(["","| Code | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 | Ranks in that order |",
                          "| --- | ---: | ---: | ---: | ---: | --- |"])
            for name in ranks[0]:
                clock=" | ".join(f"{totals[i][name]/(1000*q):.3f}" for i in (0,2,1,3))
                rank=" / ".join(str(ranks[i].index(name)+1) for i in (0,2,1,3))
                link=m.SECTIONS[key][0]+"/"+key+"_"+name+".go"
                pages.append(f"| [{name}]({link}) | {clock} | {rank} |")
            pages.append("")
    assert zeros==886 and flat==3 and total==314496*65,(total,zeros,flat)
    print(f"Verified {total:,} timed method calls and all three selected sources. {zeros} zero readings, {flat} zero medians.")
    return "\n".join(pages)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    ap=ArgumentParser(description=__doc__)
    ap.add_argument("mode",choices=("verify","write"))
    opt=ap.parse_args()
    out=compare()
    dest=HERE/"RANKING.md"
    if opt.mode=="write":
        dest.write_text(out,encoding="utf-8")
    else:
        assert dest.read_text(encoding="utf-8")==out
