"""Report an extra pass after a concurrent file listing on the first 3.15 run."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from measure import MODES, NAMES, ORIGINS, SIZES, reference, replay


def ratio(batch, control):
    return sum(r[control] for r in batch)/sum(r["selected"] for r in batch)


def tables():
    inputs = reference(1)
    first = replay("315",1,inputs)[1]
    second = replay("315",2,reference(2))[1]
    again = replay("315",1,inputs,"repeat")[1]
    page = ["# Repeat of the first Python 3.15 pass", "",
            "A local search for files ran during part of the first Python 3.15 empty-bytecode comparison. "
            "We kept that entire pass in the primary tables. This is an additional complete pass on the same inputs "
            "and in the same order after the search ended. It includes 864 in-memory calls and 864 launches. "
            "It tests sensitivity to another run. It cannot identify a causal effect of the search.", "",
            "Each ratio divides the sum of per-job control medians by the sum for the candidate. "
            "The last column asks whether the two-pass rule would change if we used the repeat with the original "
            "second pass. Both ratios have to exceed 1.10 before rounding.", "",
            "| Boundary | Size | Origin | Control | First | Repeat | Second | Decision changes |",
            "| --- | ---: | --- | --- | ---: | ---: | ---: | --- |"]
    for mode in MODES:
        for n in (SIZES if mode == "call" else (200000,)):
            for origin in (*ORIGINS,"both"):
                origins = ORIGINS if origin == "both" else (origin,)
                batches = [[run[mode,n,o,k] for k in NAMES for o in origins]
                           for run in (first,again,second)]
                for control,title in (("plain","Python"),("previous","0.41")):
                    a,b,c = (ratio(batch,control) for batch in batches)
                    first_wins = min(a,c)>1.10
                    other_wins = min(b,c)>1.10
                    change = "Yes" if first_wins != other_wins else "No"
                    page.append(f"| {mode} | {n:,} | {origin} | {title} | {a:.4f}× | "
                                f"{b:.4f}× | {c:.4f}× | {change} |")
    return "\n".join(page)+"\n"


def verify(write=False):
    text = tables()
    path = HERE / "REPEAT.md"
    if write:
        path.write_text(text,encoding="utf-8")
    else:
        assert text == path.read_text(encoding="utf-8")
    print("Checked all 1,728 samples of the additional pass")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("write","verify"))
    verify(p.parse_args().action == "write")
