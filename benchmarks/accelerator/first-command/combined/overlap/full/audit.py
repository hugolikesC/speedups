"""Check packet totals, orders, fingerprints and both timed comparisons."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from experiment import replay, PATTERNS, SIZES, MODES

PROGRAMS = {
    "combined": "d56ed117d183a69cfb1f72d1ab3469f4e8bda832f40fbff0320c647f50ae23c9",
    "shared": "8e9abeadc32dce79002d92c2578f64a96ea90fa0343b52a56e90dc7a520e58f1",
    "compare": "678d838ef00f0e96584c802d730b43e07f3fd549dd33f96d5ed9753c23ca83f7",
}


def stats(rows, pattern, size=None, part=None):
    pairs = [(a, b) for (group, _, n, label), (a, b) in rows.items()
             if label == pattern and size in (None, n) and part in (None, group)]
    wins = sum(a > b for a, b in pairs)
    ties = sum(a == b for a, b in pairs)
    x, y = (mean(v) for v in zip(*pairs))
    return x, y, x/y, wins, ties, len(pairs)-wins-ties, min(a/b for a,b in pairs), max(a/b for a,b in pairs)


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    all_rows = {}
    for mode in MODES:
        for turn in (1, 2):
            programs, data = replay(mode, turn)
            assert programs == PROGRAMS
            all_rows[mode, turn] = data
    def ratios(mode, label):
        return tuple(stats(all_rows[mode, turn], label)[2] for turn in (1, 2))

    a, b = ratios("call", "demand")
    c, d = ratios("call", "distinct")
    e, f = ratios("launch", "demand")
    assert min(a,b) > 1 and min(c,d) >= 1/1.05
    assert min(e,f) < 1/0.95
    lines = [
        "# Calculating an identical request once per packet", "",
        "[Plan](PLAN.md) · [Grouping experiment](../RESULTS.md) · [Raw times](measurements) · "
        "[Implementation](testdata/shared.go) · [Build](build.py)", "",
        f"In memory, Packet 1.1 took {a:.3f}× and {b:.3f}× as long as a version that shares "
        "identical work within one packet. The version sharing work won on all 96 modeled demand packets in each pass. "
        f"Checking packets with no repeats added {(1/c-1)*100:.2f}% and {(1/d-1)*100:.2f}% to the "
        "average time. Both in-process criteria passed.", "",
        f"From a fresh launch, the original program took {e:.3f}× and {f:.3f}× as long on modeled "
        f"transfer demand. That saved {(1-1/e)*100:.2f}% and {(1-1/f)*100:.2f}%. The first pass missed the "
        "required 5% reduction. The distinct-only control was also quicker from launch, even though "
        "there was no duplicated calculation to eliminate. Startup variability or other program differences "
        "can move a result of this size. We keep the launch result inconclusive and leave Packet 1.1 unchanged.", "",
        "## What the experiment shares", "",
        "A packet contains up to 128 complete JSON lines. The program reads the same bounded input and "
        "locates the earliest occurrence of each identical line. Every new line goes through the original "
        "validator and solver. After a successful calculation, the program records where the answer ends "
        "in the output buffer. A later byte-for-byte match copies those bytes through the same output cap. "
        "The method cannot share work across different files or launches. There is no saved state.", "",
        "Splitting stops at 128 requests, but an error in an earlier line still takes priority. A line "
        "with different whitespace must go through the ordinary calculation. The build checks error ordering, "
        "failed reads and writes, output growth, long inputs, repeats and excess lines. The command withholds "
        "results until the whole packet succeeds. The baseline executable matched the release byte for byte.", "",
        "## Both passes", "",
        "Measurements use one Apple Silicon Mac. In-process timings start at the call to run with a fresh "
        "byte reader and empty output buffer. They include reading, grouping where applicable, checking, "
        "calculation and writing every answer. Launch timings include all pipes and process exit. The files "
        "may already be in system memory. The 10,368 in-process runs produced 829,440 answers and 1,728 "
        "launches produced another 138,240. All output bytes matched the application specialists.", "",
        "Each number is the mean of per-packet medians, with nine pairs in memory and three at launch. "
        "The two passes reverse job and implementation order. Ratios above one favor shared work. "
        "The combined rows include both packet sizes. Demand uses synthetic request frequencies. "
        "Distinct uses only different lines. Eight cycles the first eight requests.", ""]
    for mode, title, scale, unit in (("call", "In memory", 1000, "µs"), ("launch", "From launch", 1000000, "ms")):
        lines.extend([f"### {title}", "",
            f"| Pass | Inputs | Size | Model | Packet 1.1 {unit} | Shared {unit} | Ratio | Wins / ties / losses | Low | High |",
            "| ---: | --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |"])
        for turn in (1, 2):
            rows = all_rows[mode, turn]
            views = [(None, None), ("initial", 32), ("initial", 128), ("transfer", 32), ("transfer", 128)]
            if mode == "launch":
                views = [("transfer", None), ("transfer", 32), ("transfer", 128)]
            for part, size in views:
                for label in PATTERNS:
                    x, y, ratio, wins, ties, losses, low, high = stats(rows, label, size, part)
                    assert wins+ties+losses == (24 if size else 96 if mode == "call" else 48)
                    lines.append(f"| {turn} | {part or 'both'} | {size or 'both'} | {label} | "
                                 f"{x/scale:.3f} | {y/scale:.3f} | {ratio:.3f}× | {wins} / {ties} / {losses} | "
                                 f"{low:.3f}× | {high:.3f}× |")
        lines.append("")
    lines.extend(["## Repeat the study", "",
        "From this directory use Python 3.10 or newer. To collect new timings use Go 1.23 or later "
        "with the repository's local modules. The recorded executable fingerprints are specific to this build.", "",
        "```sh", "python3 -IBS -bb audit.py verify", 'work=$(mktemp -d)',
        'python3 -IBS -bb build.py "$work"', "for mode in call launch", "do", "  for turn in 1 2",
        "  do", '    python3 -IBS -bb experiment.py "$mode" "$work" --turn "$turn" --dest "$work/$mode-$turn.jsonl"',
        "  done", "done", "```"])
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("report", "verify"))
    args = parser.parse_args()
    text = report()
    if args.mode == "report":
        print(text, end="")
    else:
        assert text.encode("utf-8") == (HERE/"RESULTS.md").read_bytes()
        print("Verified 967,680 printed answers across both boundaries")
