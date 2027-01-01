"""Reconstruct all packet grouping figures from the checked timing rows."""
from argparse import ArgumentParser
from statistics import mean
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from trials import replay, METHODS, SIZES, PATTERNS, GROUPS


def values(group, data, method, size=None, pattern=None):
    for (part, key, n, kind), (unique, medians) in data.items():
        if part == group and size in (None, n) and pattern in (None, kind):
            yield medians[method]


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    (fp0, allocations), (fp1, first), (fp2, second) = map(replay, (0, 1, 2))
    assert fp0 == fp1 == fp2
    ranking = sorted(METHODS, key=lambda k: sum(values("initial", first, k)))
    best = ranking[0]
    assert best == "CI"
    passes = first, second
    ratios = [sum(values("transfer", p, "Map"))/sum(values("transfer", p, best)) for p in passes]
    lines = [
        "# Recognizing repeated work in one packet", "",
        "[Plan](PLAN.md) · [All methods](solvers) · [Measurements](measurements) · [Runner](trials.py)", "",
        f"[{best}](solvers/repeat_{best}.go) had the lowest total time on the initial 144 packets in pass one. "
        f"On 144 other packets, a Go map took {ratios[0]:.3f}× and {ratios[1]:.3f}× as long to find the "
        "earliest identical request. This comparison stops before processing the requests. It does not measure "
        "the speed of the command or the benefit of skipping any calculation.", "",
        "The selected algorithm puts lines into buckets by the low byte of their length. It checks the full "
        "length and compares short lines byte for byte. For long lines of the same length it builds a tree "
        "of positions where bytes differed. Equal inputs always follow the same branches. A leaf is only "
        "accepted after checking every byte. A split keeps both distinct lines. Earlier rows are processed first. "
        "At most 128 rows leave one high bit available to distinguish leaf indices from branch indices.", "",
        "Many distinct short lines of the same size can force up to 8,128 comparisons. A long-line tree can "
        "be skewed. The input and packet count are bounded. Whitespace differences count as different requests. "
        "The grouping data lasts only for the current packet.", "",
        "## Transfer packets", "",
        "Each row represents 24 modeled applications. Demand uses the application model, distinct keeps only "
        "unique lines and eight cycles the first eight. The timings are means of per-packet medians in nanoseconds, "
        "with eleven blocks in each pass. Allocations are measured independently per packet. Each group of three "
        "rows uses the same 128-request pool within an application. These frequencies are synthetic.", "",
        "| Pass | Jobs | Demand model | Unique | Map ns | CI ns | Ratio | Wins / ties / losses | Map allocs | CI allocs |",
        "| ---: | ---: | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |"]
    for number, rows in enumerate(passes, 1):
        for size in SIZES:
            for pattern in PATTERNS:
                keys = [s for s in rows if s[0] == "transfer" and s[2:] == (size, pattern)]
                assert len(keys) == 24
                a, b = ([rows[s][1][m] for s in keys] for m in ("Map", best))
                wins = sum(i > j for i, j in zip(a, b))
                ties = sum(i == j for i, j in zip(a, b))
                unique = mean(rows[s][0] for s in keys)
                ma, ca = (mean(allocations[s][1][m] for s in keys) for m in ("Map", best))
                lines.append(f"| {number} | {size} | {pattern} | {unique:.2f} | {mean(a):.2f} | {mean(b):.2f} | "
                             f"{sum(a)/sum(b):.3f}× | {wins} / {ties} / {24-wins-ties} | {ma:.2f} | {ca:.2f} |")
    lines += ["", "## Every method in initial ranking order", "",
              "All figures below are means over 144 packets. Allocation counts use the transfer group. "
              "The comparison checked 1,921 cases per method against exhaustive grouping, followed by "
              "158,400 timed grouping calls on one Apple Silicon Mac. Pass two reversed both orders.", "",
              "| Method | Initial 1 ns | Initial 2 ns | Transfer 1 ns | Transfer 2 ns | Allocations |",
              "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for k in ranking:
        title = "[Map](bench.go)" if k == "Map" else f"[{k}](solvers/repeat_{k}.go)"
        cells = " | ".join(f"{mean(values(group, p, k)):.2f}" for group in GROUPS for p in passes)
        lines.append(f"| {title} | {cells} | {mean(values('transfer', allocations, k)):.2f} |")
    lines += ["", "## Repeat the checks", "",
              "From this folder use Python 3.10 or newer. The first command verifies the stored rows. "
              "New timings also need Go. Keep raw results in a fresh directory.", "",
              "```sh", "python3 -IBS -bb audit.py verify", 'work=$(mktemp -d)',
              'python3 -IBS -bb trials.py build "$work/group"',
              'python3 -IBS -bb trials.py check "$work/group"',
              'for i in 0 1 2', 'do',
              '  python3 -IBS -bb trials.py record "$work/group" --turn "$i" --dest "$work/group-$i.jsonl"',
              'done', "```"]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=("report", "verify"))
    args = ap.parse_args()
    page = report()
    if args.action == "report":
        print(page, end="")
    else:
        assert page.encode("utf-8") == (HERE/"RESULTS.md").read_bytes()
        print("Verified two grouping passes and one allocation pass")
