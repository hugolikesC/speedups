"""Audit complete literal search measurements without rerunning the clock."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure import replay, BLOCKS, METHODS
from documents import GROUPS, NAMES


def sample(data, stage, size=None, group=None):
    rows = [r for (g, a, _, n), r in data.items()
            if g == stage and (group is None or a == group) and (size is None or n == size)]
    assert rows
    return rows


def total(rows, method):
    return sum(r[method] for r in rows)


def score(rows, method):
    control = [min(r["Direct"], r["Outside"]) for r in rows]
    target = [r[method] for r in rows]
    wins = sum(a < b for a, b in zip(target, control))
    ties = sum(a == b for a, b in zip(target, control))
    ratios = [a / b for a, b in zip(control, target)]
    t = sum(target)
    return dict(x=sum(control)/t, lo=min(ratios), middle=median(ratios),
                raw=sum(control)/len(rows)/1e6, time=t/len(rows)/1e6,
                direct=total(rows, "Direct")/t, outside=total(rows, "Outside")/t,
                count=f"{wins} / {ties} / {len(rows)-wins-ties}")


def report():
    header, tables = replay()
    names = header["methods"]
    assert all(len(sample(d, "initial")) == 72 and len(sample(d, "transfer")) == 100 for d in tables)
    first = sample(tables[0], "initial")
    ranking = sorted(names, key=lambda k: total(first, k))
    selected = next(k for k in ranking if k in NAMES)
    runner = next(k for k in ranking if k in NAMES and k != selected)
    checks = len(names) * BLOCKS * sum(map(len, tables))
    lines = ["# One search across many files in memory", "",
        "[Plan](PLAN.md) · [Workloads](applications) · [Queries](queries) · [Runner](measure.py) · "
        "[Raw timings](measurements) · [Verification](audit.py)", "",
        f"The first pass on 72 generated problems selected [{ranking[0]}](solvers/match_{ranking[0]}.go). "
        "We kept that choice for every search on the 243 public files. "
        "The two controls use the same standard Go byte search in two different loop orders. "
        "For each job we compare with the lower of their two medians, a stronger control than always "
        "choosing one order. The clock includes all search preparation and the returned matrix. "
        "It starts with the bytes in memory and excludes program startup and file reads.", "",
        "## Results on the public files", "",
        "The 58 guides, 71 reports, 78 Python files and 36 Go command files come from the "
        "[same published revision](https://github.com/hugolikesC/speedups/tree/" + header["source"] + "). "
        "Each of 24 authored lists supplies searches for one, eight and 64 terms. "
        "Combining neighbouring lists gives the 192-term requests. A single common list of 1,024 terms "
        "is applied to the four collections separately. These last four jobs share the same query.", "",
        "| Terms | Jobs per pass | Faster control / chosen, pass 1 | Pass 2 | 1.10× in both |",
        "| ---: | ---: | ---: | ---: | --- |"]
    for n in (1, 8, 64, 192, 1024):
        rows = [sample(d, "transfer", n) for d in tables]
        assert all(len(r) == (4 if n == 1024 else 24) for r in rows)
        a, b = [score(r, selected)["x"] for r in rows]
        lines.append(f"| {n:,} | {len(rows[0])} | {a:.3f}× | {b:.3f}× | "
                     f"{'Yes' if min(a,b) >= 1.1 else 'No'} |")
    lines += ["", f"## How {selected} searches", "",
        "For small jobs it uses ordinary byte search. For larger batches it estimates which adjacent "
        "byte pairs are rare and picks one within each term. It scans for those pairs and checks the "
        "full candidate before reporting a match. A successful term can be skipped for the rest of "
        "that file. Duplicate terms still get distinct bits. If a file produces too many candidate "
        "checks, an Aho–Corasick search handles that file and those still to come.", "",
        "This is a comparison with repeated ordinary searches. Other multi-pattern methods also avoid "
        "checking every term against every file separately. The table of alternatives below shows how "
        "much closer those methods can be. The queries were written for this experiment. Different "
        "text, short terms or long repeated fragments can change the tradeoff.", "",
        "## Both controls and individual losses", "",
        "Times are means of per-job medians in milliseconds. Each median uses seven shuffled blocks. "
        "Ratios divide summed control medians by summed candidate medians, except for the median and "
        "minimum individual ratios. Wins use the faster control per job. Larger than one favors the "
        "selected method. Direct visits files first. Outside visits search terms first.", "",
        "| Set | Pass | Terms | Control ms | Chosen ms | Direct | Outside | Faster | Median | Minimum | Wins / ties / losses |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for stage, sizes in (("transfer", (1,8,64,192,1024)), ("initial", (8,64,192))):
        for t, table in enumerate(tables, 1):
            for n in sizes:
                s = score(sample(table, stage, n), selected)
                lines.append(f"| {stage} | {t} | {n:,} | {s['raw']:.5f} | {s['time']:.5f} | "
                             f"{s['direct']:.3f}× | {s['outside']:.3f}× | {s['x']:.3f}× | "
                             f"{s['middle']:.3f}× | {s['lo']:.3f}× | {s['count']} |")
    lines += ["", "## By collection", "", "Each cell gives both passes against the faster control per job.", "",
              "| Files | 1 term | 8 terms | 64 terms | 192 terms | 1,024 terms |",
              "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for group in GROUPS:
        row = [group]
        for n in (1,8,64,192,1024):
            cell = [score(sample(d, "transfer", n, group), selected)["x"] for d in tables]
            row.append(" / ".join(f"{v:.2f}×" for v in cell))
        lines.append("| " + " | ".join(row) + " |")
    errors = header["errors"]
    excluded = ", ".join(f"{k} ({errors[k]})" for k in NAMES if k in errors) or "none"
    lines += ["", "## Selection and alternatives", "",
        f"Each method was checked against 875 test matrices and all 172 workloads. Exclusions were {excluded}. "
        f"All {checks:,} timed matrices were checked again. The methods below are ordered by the sum of "
        f"medians on the first generated set, with ties in [source order](solvers/bench.go). "
        f"All columns are sums in milliseconds. The closest other proposal on the selection data was "
        f"[{runner}](solvers/match_{runner}.go). The public-file columns did not influence selection.", "",
        "| Method | Generated 1 | Generated 2 | Public 1 | Public 2 |",
        "| --- | ---: | ---: | ---: | ---: |"]
    for method in ranking:
        file = f"match_{method}.go" if method in NAMES else "bench.go"
        sums = [total(sample(d, stage), method) / 1e6 for stage in ("initial","transfer") for d in tables]
        lines.append(f"| [{method}](solvers/{file}) | " + " | ".join(f"{v:.3f}" for v in sums) + " |")
    lines += ["", "## Reproduce", "",
        "The two passes ran on one Apple Silicon Mac using Go 1.27.5 with one logical processor. "
        "The second pass reversed job and method order. The operating system could retain pages in memory. "
        "These runs used no persistent search index. The audit reconstructs inputs from local Git history, "
        "checks input digests and timing shapes, and rebuilds the tables. To recheck all search results "
        "or collect new times, use the Go program as shown below in a trusted full checkout.", "",
        "~~~sh", "python3 -IBS -bb audit.py verify", 'work=$(mktemp -d)',
        'CGO_ENABLED=0 go build -buildvcs=false -trimpath -o "$work/match" solvers/*.go',
        'python3 -IBS -bb measure.py "$work/match"', 'python3 -IBS -bb measure.py "$work/match" --dest "$work/times"', "~~~"]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("report", "verify"))
    if p.parse_args().action == "report":
        print(report(), end="")
    else:
        assert (HERE / "RESULTS.md").read_bytes() == report().encode("utf-8")
        print("Verified first-call literal search measurements")
