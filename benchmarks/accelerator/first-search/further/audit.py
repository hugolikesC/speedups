"""Rebuild the search comparison from recorded times and the exact inputs."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import replay, METHODS, BLOCKS, SIZES, NAMES
from build import EARLIER

CONTROL = [k for _,k in EARLIER]


def link(key):
    old = {k:name for name,k in EARLIER}
    path = "../solvers/match_" + old[key] if key in old else "solvers/scan_" + key
    return f"[{key}]({path}.go)"


def sample(table, new, size=None):
    return [(k,r) for k,r in table.items()
            if (k[0] == "new") == new and (size is None or k[3] == size)]


def total(rows, key):
    return sum(row[key] for _,row in rows)


def score(rows, winner, controls):
    older = [min(r[k] for k in controls) for _,r in rows]
    current = [r[winner] for _,r in rows]
    ratios = [x/y for x,y in zip(older,current)]
    worst = min(range(len(rows)),key=ratios.__getitem__)
    best = max(range(len(rows)),key=ratios.__getitem__)
    key = lambda i: rows[i][0][1]
    split = [sum(x>1 for x in ratios),sum(x==1 for x in ratios),sum(x<1 for x in ratios)]
    return (sum(older)/sum(current), sum(older)/1e6, sum(current)/1e6, median(ratios),
            f"{key(worst)} {ratios[worst]:.3f}×",f"{key(best)} {ratios[best]:.3f}×",
            " / ".join(str(v) for v in split))


def report():
    head, tables = replay()
    order = sorted(head["methods"], key=lambda k:total(sample(tables[0],False),k))
    new = [k for k in order if k in NAMES]
    pick, runner = new[:2]
    observations = len(tables)*len(tables[0])*len(order)*BLOCKS
    assert all(len(sample(t,True)) == 96 and len(sample(t,False)) == 172 for t in tables)
    lines = ["# A second pass at speeding up literal search","",
        "[Plan](PLAN.md) · [New data](transfer) · [Build](build.py) · [Measurement](compare.py) · "
        "[Times](measurements) · [Verification](audit.py)","",
        f"On the 172 known jobs, {link(pick)} ranked {order.index(pick)+1} of {len(order)} in pass one. "
        f"It was the fastest new proposal, ahead of {link(runner)}. We carried it forward at every size. "
        f"The three earlier implementations were {link('Prior')} (BY in the first experiment), "
        f"{link('Trie')} (BH) and {link('Pairs')} (AE). Letters here refer to new proposals.","",
        "Across the 96 separate jobs, Prior took 1.137× and 1.133× as long as G. G beat Prior on "
        "68 of 96 jobs in each pass. With 96 terms G also beat the strongest earlier method per job by "
        "more than 10% in both passes. At 512 and 1,024 terms it fell behind that stronger comparison. "
        "The earlier Trie implementation alone finished all 96 jobs faster in total than G.","",
        "G skips positions by checking a short window every one, two or three bytes. It puts each term "
        "in several buckets so every possible alignment still gets checked. The window can identify "
        "several different strings, so a full comparison decides each match. Too many failed checks "
        "trigger an Aho–Corasick search. This still has a setup cost. A large set of related terms can "
        "favor building the trie from the outset.","",
        "## Separate workloads","",
        "Each comparison divides the sum of per-job control medians by the sum for the chosen method. "
        "Above one favors the new method. Best of three takes the fastest earlier median separately "
        "for each input using hindsight. Each size includes 24 new synthetic jobs. The same 24 themes "
        "recur across sizes. None of these timings include a file read or program launch.","",
        "| Terms | Control | Pass 1 | Pass 2 | At least 1.10× twice |",
        "| ---: | --- | ---: | ---: | --- |"]
    details = []
    for size in [x[2] for x in SIZES]+[None]:
        label = "All" if size is None else f"{size:,}"
        for name,group in (("Prior",["Prior"]),("Best of three",CONTROL)):
            scores = [score(sample(t,True,size),pick,group) for t in tables]
            yes = "Yes" if all(x[0]>=1.1 for x in scores) else "No"
            lines.append(f"| {label} | {name} | {scores[0][0]:.3f}× | {scores[1][0]:.3f}× | {yes} |")
            for turn,(_,a,b,mid,lo,hi,split) in enumerate(scores,1):
                details.append(f"| {label} | {name} | {turn} | {a:.3f} | {b:.3f} | {mid:.3f}× | "
                               f"{lo} | {hi} | {split} |")
    lines += ["","## Where the result reversed","",
              "Times are sums in milliseconds. Median, lowest and highest use individual ratios. "
              "The letters next to the extremes identify workloads in the transfer folder.","",
              f"| Terms | Control | Pass | Control ms | {pick} ms | Median | Lowest | Highest | Wins / ties / losses |",
              "| ---: | --- | ---: | ---: | ---: | ---: | --- | --- | --- |",*details,"",
              "## Selection and all timings","",
              "Rows follow the first known pass. Values are sums of seven-observation job medians in "
              "milliseconds. Both pass orders cover the same data. Reversing the order is a check on "
              "timing stability. It does not produce new workloads.","",
              "| Method | Known 1 | Known 2 | Separate 1 | Separate 2 |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for key in order:
        sums=[total(sample(t,stage),key)/1e6 for stage in (False,True) for t in tables]
        lines.append(f"| {link(key)} | "+" | ".join(f"{x:.3f}" for x in sums)+" |")
    for turn,table in enumerate(tables,1):
        rows = sample(table,True)
        alt = min(new[1:],key=lambda k:total(rows,k))
        x = total(rows,alt)/total(rows,pick)
        lines += ["", f"In separate pass {turn}, the quickest other new proposal was {alt}. "
                      f"Its total time divided by the time for {pick} was {x:.3f}×."]
    excluded = ", ".join(f"{k} ({v})" for k,v in sorted(head["errors"].items())) or "none"
    lines += ["","## Checks and reproduction","",
        f"The first failures and exclusions were {excluded}. Eligibility checks covered 1,259 boundary "
        f"and compatibility cases plus 268 timed inputs. The harness verified {observations:,} timed "
        "answers outside the clock against Python byte membership. All setup inside each search and "
        "the full returned matrix are included. Go 1.27.5 ran with one logical processor on one "
        "Apple Silicon Mac.","",
        "In a trusted checkout with local Git history, verify the data and tables with Python 3.10 "
        "or later. The final three commands rebuild the program and collect fresh samples.","",
        "~~~sh","python3 -IBS -bb audit.py verify",'work=$(mktemp -d)',
        'python3 -IBS -bb build.py "$work/search"',
        'python3 -IBS -bb compare.py "$work/search" --dest "$work/times"', "~~~"]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("report","verify"))
    content = report().encode("utf-8")
    if parser.parse_args().action == "report":
        sys.stdout.buffer.write(content)
    else:
        assert (HERE/"RESULTS.md").read_bytes() == content
        print("Verified second literal search study and separate transfer")
