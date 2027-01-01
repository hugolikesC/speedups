"""Verify the search and output studies and regenerate their tables."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import launch
import memory

CONTROLS=(("Original",("original",)),("Writer only",("writer",)),
          ("Best other",("trie","pairs","ac-control")))


def results():
    head,tables=launch.replay()
    identity=head["identity"]
    peaks=memory.replay(identity)
    src=HERE.parents[1]
    for local,path in (("numbers.go","output/solvers/append_AY.go"),
                       ("stride.go","further/solvers/scan_G.go"),
                       ("pairs.go","solvers/match_AE.go"),("trie.go","solvers/match_BH.go")):
        assert (HERE/local).read_bytes()==(src/path).read_bytes()
    assert (HERE/"decision.go").read_bytes().startswith((src/"choice/solvers/choose_BY.go").read_bytes())
    assert len(launch.PROGRAMS)*len(tables)*len(tables[0])*launch.BLOCKS==11760
    simple,allrows,absolute=[],[],[]
    for group,sizes in launch.SETS.items():
        for n in (*sizes,None):
            part=[[v for key,v in table.items() if key[0]==group and (n is None or key[3]==n)] for table in tables]
            label="All" if n is None else f"{n:,}"
            for j,rows in enumerate(part,1):
                assert len(rows)==(24 if n is not None and (group=="folders" or n!=1024)
                                   else (4 if n==1024 else (100 if group=="project" else 96)))
                sums=[sum(r[k] for r in rows)/1e6 for k in launch.PROGRAMS]
                absolute.append(f"| {group} | {label} | {j} | "+" | ".join(f"{x:.3f}" for x in sums)+" |")
            for name,controls in CONTROLS:
                pair=[]
                for j,rows in enumerate(part,1):
                    cost=[min(r[k] for k in controls) for r in rows]
                    candidate=[r["speedfind"] for r in rows]
                    pair.append(sum(cost)/sum(candidate))
                    ratios=[u/v for u,v in zip(cost,candidate)]
                    counts=[sum(v>1 for v in ratios),sum(v==1 for v in ratios),sum(v<1 for v in ratios)]
                    allrows.append(f"| {group} | {label} | {j} | {name} | {pair[-1]:.3f}× | "
                        f"{median(ratios):.3f}× | {min(ratios):.3f}× | "+" / ".join(map(str,counts))+" |")
                if name=="Original":
                    simple.append(f"| {group} | {label} | {len(part[0])} | {pair[0]:.3f}× | "
                        f"{pair[1]:.3f}× | "+("Yes" if min(pair)>=1.1 else "No")+" |")
    peak_rows=[]
    for group in ("dense","sparse"):
        for n in memory.LEVELS:
            for turn,table in enumerate(peaks,1):
                row=table[n,group]
                speed=[row[k][0]/1e6 for k in ("original","writer","speedfind")]
                rss=[row[k][1]/(1<<20) for k in ("original","writer","speedfind")]
                peak_rows.append(f"| {group} | {n:,} | {turn} | "+" | ".join(f"{x:.2f}" for x in rss+speed)+
                    f" | {speed[0]/speed[2]:.3f}× | {(1-rss[2]/rss[0])*100:.1f}% |")
    groups=2*len(memory.LEVELS)
    assert groups*len(peaks)*len(memory.PROGRAMS)*memory.BLOCKS==180
    size=2048*(len(memory.unit("dense"))+1)+2
    lines=["# Speedfind 1.1 from launch through output","",
        "[Plan](PLAN.md) · [How the method was chosen](../../choice/RESULTS.md) · "
        "[Output study](../../output/RESULTS.md) · [Measurements](measurements) · [Audit](audit.py)","",
        "The main gain was lower memory consumption on dense output. On 2,048 copies of one tiny file "
        "with all 4,096 terms present, peak resident memory fell from about 269 MiB to 6.4 MiB. "
        "The original command took 1.88× to 2.09× as long. On the same input with no matches, "
        "the time advantage disappeared. The build that changed just the writer recovered most of "
        "the memory saving.","",
        "On 96 synthetic folder searches, only the 1,024-term group cleared our two-pass 1.10× time "
        "rule against the original. The original took 1.20× and 1.25× as long as the new command. "
        "Across the 100 project-file requests, total time changed by less than 2% per pass. "
        "Neither collection cleared the rule against the fastest alternative per job.","",
        "## Launch to exit","",
        "We timed 11,760 launches. Each included opening the list of terms and all documents, "
        "preparing one search, collecting JSON and waiting for exit. Python byte membership gave "
        "the expected listing. Each output was compared byte for byte after timing. No search index "
        "was reused. The system could keep file pages in memory. Installation, test generation and "
        "reference calculations were outside the clock.","",
        "Each pass had five shuffled blocks per job. The second reversed job and program order. "
        "The ratio is the sum of the original per-job medians divided by the corresponding new sum. "
        "Above one favors 1.1. Project jobs are previous queries on the published source tree. "
        "Folder jobs are 24 synthetic designs at four sizes. They use the same file contents as "
        "the in-memory study. The comparisons are follow-ups, with no distributional claim.","",
        "| Collection | Terms | Jobs | Pass 1 | Pass 2 | At least 1.10× twice |",
        "| --- | ---: | ---: | ---: | ---: | --- |",*simple,"",
        "## Peak memory and output time","",
        f"We measured 180 more launches with 4,096 identical queries. At 2,048 file arguments the "
        f"dense response contains {2048*4096:,} matches and {size:,} bytes of JSON. Each file argument "
        "names the same one-byte file. The sparse response has no matches. The benchmark includes "
        "writing stdout to a temporary file. Every byte was checked afterwards. Memory is the median "
        "child high-water mark from wait4 on macOS. A positive reduction favors the new command. "
        "Only a reduction of at least 10% in both passes counts as a memory gain.","",
        "| Case | Files | Pass | Original MiB | Writer MiB | 1.1 MiB | Original ms | Writer ms | 1.1 ms | Time ratio | RSS reduction |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",*peak_rows,"",
        "## Individual reversals","",
        "Writer only retains the original matcher and changes the output code. Best other uses the "
        "lowest median from the earlier trie, pair filter and Rust Aho–Corasick programs separately "
        "for each job. This uses hindsight. Median and minimum refer to individual ratios. The last "
        "column counts jobs for the new command.","",
        "| Collection | Terms | Pass | Control | Ratio | Median | Minimum | Wins / ties / losses |",
        "| --- | ---: | ---: | --- | ---: | ---: | ---: | --- |",*allrows,"",
        "## Summed medians in milliseconds","",
        "| Collection | Terms | Pass | 1.1 | Original | Writer | Trie | Pairs | Rust |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",*absolute,"",
        "## Reproduction","",
        "The runs used Go 1.27.5 with one logical processor and the same Rust control as the "
        "[first launch study](../RESULTS.md) on one Apple Silicon Mac. The first command below "
        "rebuilds the input identities, checks the recorded control binaries against that study, "
        "cross-checks response digests across passes, and regenerates all tables. It does not "
        "repeat the searches. The remaining commands use Go, Rust and Python 3.10 or later in a "
        "trusted complete checkout to rebuild, check and measure the programs. The historical "
        "comparison requires identical control binaries. Use the original toolchains and settings.","",
        "~~~sh","python3 -IBS -bb audit.py verify",'work=$(mktemp -d)',
        'python3 -IBS -bb compile.py "$work/bin"',"go test .",
        'python3 -IBS -bb check.py "$work/bin/speedfind"',
        'python3 -IBS -bb launch.py "$work/bin" "$work/times"',
        'python3 -IBS -bb memory.py "$work/bin" "$work/times"', "~~~"]
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("report","verify"))
    args=parser.parse_args()
    content=results().encode("utf-8")
    if args.action=="report":
        sys.stdout.buffer.write(content)
    else:
        assert (HERE/"RESULTS.md").read_bytes()==content
        print("Verified 11,760 launch observations and 180 peak memory observations")
