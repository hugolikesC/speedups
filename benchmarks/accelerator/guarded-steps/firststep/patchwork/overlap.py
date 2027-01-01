"""Count only improvements repeated on both turns in both environments."""
from pathlib import Path
import sys
import argparse

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import audit as a

PAIRS=(
    ("Import and first answer against 0.2.0","released","new"),
    ("Import and first answer against one region","old","new"),
    ("Import and first answer against literal Python","solve","new"),
    ("Import and first answer against better ready Python","best","new"),
    ("New command against 0.2.0 command","outer_tool","outer_combined"),
    ("New command against better Python process","outer_best","outer_combined"),
    ("New command against unchecked C","outer_fast","outer_combined"),
    ("Full Python process against 0.2.0","outer_released","outer_new"),
)


def render():
    tables=[]
    previous=None
    for root in (HERE,HERE/"linux"):
        head,stats,traces,hashes=a.read(root,False,None)
        assert hashes==(root/"measurements.sha256").read_text()
        if previous is not None:
            assert traces==previous
        previous=traces
        tables.append(stats)
    keys=next(a.groups())[1]
    assert len(keys)==96
    out=["# Which gains survived all four comparisons?","",
         "For each of the 96 primary jobs take the lowest ratio across both turns on both systems. "
         "Count the jobs whose minimum strictly exceeds each threshold. No pooling across jobs or operating "
         "systems. The systems share one processor. This is an exploratory cross-check of the "
         "[original results](RESULTS.md) using the [Mac](measurements) and [Debian](linux/measurements) records.","",
         "| Measurement | >1× | >1.25× | >2× | >5× | >10× | >20× | >50× | Lowest ratio | Highest minimum |",
         "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |"]
    for title,source,target in PAIRS:
        ratios=[(min(db[t,k,n][source]/db[t,k,n][target] for db in tables for t in (1,2)),k,n)
                for k,n in keys]
        cells=[str(sum(value>cut for value,_,_ in ratios)) for cut in (1,1.25,2,5,10,20,50)]
        for value,k,n in (min(ratios),max(ratios)):
            cells.append(f"{value:.6g}× {k} {n}")
        out.append("| "+" | ".join([title]+cells)+" |")
    out.extend(["","## The strongest case against the better ready Python function","",
        "Only one pair exceeded fiftyfold in all four comparisons. The [N3 function](../motifs/unseen/n3.py) "
        "interprets each byte as a pressure change and duration. The [P3 fixture](panel.py) is a synthetic "
        "display refresh pattern with four short disturbances. These were crossed as part of the full panel. "
        "This is a selected example of the underlying computation on constructed bytes, not a measured sensor deployment.","",
        "| System | Turn | Faster Python (ms) | Import and answer (ms) | Ratio | Skipped updates |",
        "| --- | ---: | ---: | ---: | ---: | ---: |"])
    for system,db in zip(("macOS","Debian VM"),tables):
        for t in (1,2):
            row=db[t,"n3","p3"]
            x,y=row["best"],row["new"]
            skipped=previous[t,"n3","p3"][2][1][2]
            out.append(f"| {system} | {t} | {x/1e6:.5f} | {y/1e6:.5f} | {x/y:.4f}× | {skipped:,} |")
    out.extend(["","The comparison charges discovery and import. It leaves interpreter launch and input reads "
        "outside the first-answer clock. Every job still checks the supplied bytes. When charging a whole "
        "command against unchecked C, only 12 of 96 jobs won in all four comparisons.","",
        "Run `python3 -IBS -bb overlap.py verify` to check this report against the original records."])
    return "\n".join(out)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("verify","write"))
    file=HERE/"OVERLAP.md"
    result=render().encode("utf-8")
    if cli.parse_args().action=="write":
        file.write_bytes(result)
    else:
        assert file.read_bytes()==result
    print("Verified 96 jobs, four conditions and eight comparisons")
