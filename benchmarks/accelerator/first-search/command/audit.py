"""Rebuild the speedfind command comparison from recorded launches."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
import sys

if not __debug__:
    raise RuntimeError("enable assertions")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure

REPEATED = ("direct", "outside")
MULTI = ("trie", "pairs", "ac-control")
GROUPS = {"Faster repeated search": REPEATED, "Fastest other multi-pattern": MULTI}
COUNTS = {1: 24, 8: 24, 64: 24, 192: 24, 1024: 4}


def compare(rows, controls):
    base = [min(row[name] for name in controls) for row in rows]
    chosen = [row["speedfind"] for row in rows]
    ratios = [a / b for a, b in zip(base, chosen, strict=True)]
    wins = sum(a > b for a, b in zip(base, chosen, strict=True))
    ties = sum(a == b for a, b in zip(base, chosen, strict=True))
    losses = len(rows) - wins - ties
    return sum(base), sum(chosen), median(ratios), min(ratios), wins, ties, losses


def report():
    tables = measure.replay()
    assert len(tables) == 2 and measure.BLOCKS == 5
    assert measure.PROGRAMS == ("speedfind", *REPEATED, *MULTI)
    assert measure.SIZES == tuple(COUNTS)
    assert tables[0].keys() == tables[1].keys()
    controls = {**GROUPS, **{p: (p,) for p in REPEATED + MULTI}}
    summary = []
    details = []
    passed = set()
    for size, count in COUNTS.items():
        samples = [[row for key, row in table.items() if key[2] == size] for table in tables]
        assert all(len(rows) == count for rows in samples)
        for label, names in controls.items():
            results = [compare(rows, names) for rows in samples]
            ok = all(10 * a >= 11 * b for a, b, *_ in results)
            if ok:
                passed.add((size, label))
            ratios = [a / b for a, b, *_ in results]
            if label in GROUPS:
                summary.append(f"| {size:,} | {count} | {label} | {ratios[0]:.3f}× | "
                               f"{ratios[1]:.3f}× | {'Yes' if ok else 'No'} |")
            for turn, (a, b, middle, low, w, t, loss) in enumerate(results, 1):
                details.append(f"| {size:,} | {turn} | {label} | {a / 1e6:.3f} | {b / 1e6:.3f} | "
                               f"{a / b:.3f}× | {middle:.3f}× | {low:.3f}× | {w} / {t} / {loss} |")
            if size == 1024 and names == REPEATED:
                large = sorted(ratios)
    assert (1024, "Faster repeated search") in passed
    assert all((size, "Fastest other multi-pattern") not in passed for size in COUNTS)
    lines = [
        "# How long does one search take from launch to exit?", "",
        "[Plan](PLAN.md) · [In-memory comparison](../RESULTS.md) · [Launch records](measurements) · [Audit](audit.py)", "",
        f"With 1,024 terms, the faster repeated search for each job took {large[0]:.2f}× to "
        f"{large[1]:.2f}× as long as speedfind across the two passes. All four jobs used the same "
        "term list on different collections. Against the fastest of the three other multi-pattern "
        "programs per job, speedfind never reached 1.10× in both passes at any size.", "",
        "## What the clock includes", "",
        "Each launch opened the term list and documents, prepared the matcher and returned JSON "
        "listing the matching term line numbers for each document. Timing included collecting "
        "the output and waiting for exit. The runner then compared every output byte with the "
        "expected answer from Python byte membership. Installation, test file creation and "
        "verification were outside the clock. The operating system could cache files. "
        "No program reused a search index.", "",
        "The study reused 100 known jobs across 243 project files on one Apple Silicon Mac. "
        "Each pass ran five shuffled blocks per job with all six programs in each block. "
        "The second pass reversed job and program order. That gives 6,000 launches. "
        "These measurements do not predict results on unseen collections.", "",
        "## Six programs", "",
        "Five Go programs shared a front end and ran with GOMAXPROCS set to 1. "
        "The Rust program used the same input and output format.", "",
        "| Program | Matching method |", "| --- | --- |",
        "| speedfind | BY byte-pair filter with fallback, selected in the earlier study |",
        "| direct | Repeated Go byte search, files first |",
        "| outside | Repeated Go byte search, terms first |",
        "| trie | BH, second in the earlier selection |",
        "| pairs | AE, third in the earlier selection |",
        "| ac-control | Rust aho-corasick with overlapping matches, stopping once all terms are found |", "",
        "## Two comparisons per size", "",
        "For each job in each pass, take the median of five launches per program. "
        "The repeated search comparison takes the lower median of direct and outside. "
        "The multi-pattern comparison takes the lowest median of trie, pairs and ac-control. "
        "Both choices use hindsight and may select different programs for different jobs.", "",
        "Divide the sum of control medians by the sum for speedfind. Above one favors speedfind. "
        "The plan requires at least 1.10× in each pass for the same size and control.", "",
        "| Terms | Jobs per pass | Control | Pass 1 | Pass 2 | Meets rule |",
        "| ---: | ---: | --- | ---: | ---: | --- |", *summary, "",
        "## All comparisons", "",
        "Times are sums of per-job medians in milliseconds. Median and minimum refer to individual "
        "job ratios. Wins, ties and losses count jobs from speedfind’s perspective.", "",
        "| Terms | Pass | Control | Control ms | speedfind ms | Ratio | Median | Minimum | Wins / ties / losses |",
        "| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |", *details, "",
        "## Reproduce", "",
        "Run from this directory with Python 3.10 or later in a full checkout with Git history. "
        "Verification reconstructs the inputs, checks the recorded job identities and timing structure "
        "and compares the rebuilt report byte for byte. It launches no search programs.", "",
        "~~~sh", "python3 -IBS -bb audit.py verify", "python3 -IBS -bb audit.py report", "~~~", "",
        "For new measurements, use Go and Rust with Cargo. The commands build all six programs, "
        "test the command and matcher, then record two passes in a fresh directory.", "",
        "~~~sh", 'work=$(mktemp -d)', 'python3 -IBS -bb build.py "$work/bin"',
        "go test .", "python3 -IBS -bb check.py",
        'python3 -IBS -bb measure.py "$work/bin" "$work/times"', "~~~",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("report", "verify"))
    action = parser.parse_args().action
    data = report().encode("utf-8")
    if action == "report":
        sys.stdout.buffer.write(data)
    else:
        assert (HERE / "RESULTS.md").read_bytes() == data
        print("Verified 6,000 speedfind study launches")
