"""Render the two verified records as Markdown without invoking CE."""

import argparse
import math
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial as t


def _groups(records):
    for regime in t.w.REGIMES:
        for cap in t.w.CAPS:
            yield f"{regime} / {cap}", [r for r in records
                                       if r["regime"] == regime and r["budget"] == cap]


def _median_ns(r, method):
    return statistics.median(times[order.index(method)]
                             for times, order in zip(r["ns"][1:], r["order"][1:]))


def _ratio(r, method):
    return _median_ns(r, method) / _median_ns(r, "ce")


def _gm(rows, method):
    return math.exp(math.fsum(math.log(_ratio(r, method)) for r in rows) / len(rows))


def _tally(ratios):
    wins = sum(x > 1 for x in ratios)
    ties = sum(x == 1 for x in ratios)
    return f"{wins}/{ties}/{len(ratios) - wins - ties}"


def _performance(record):
    info = record["host"]
    version = ".".join(map(str, info["python"]))
    rows = record["trials"]
    controls = t.m.METHODS[:-1]
    lines = [
        f'## {info["implementation"]} {version} on {info["platform"]} {info["machine"]}',
        "",
        "| Method | Warm passes ms | Sum of medians ms | GM method / CE | CE W/T/L |",
        "|---|---:|---:|---:|---:|",
    ]
    for m in t.m.METHODS:
        warm = sum(r["ns"][0][r["order"][0].index(m)] for r in rows)
        total = sum(_median_ns(r, m) for r in rows)
        tally = "—" if m == "ce" else _tally([_ratio(r, m) for r in rows])
        lines.append(f"| {m} | {warm/1e6:.3f} | {total/1e6:.3f} | {_gm(rows,m):.3f} | {tally} |")
    lines += [
        "",
        "Each cell under a control gives the paired GM of its time divided by CE time. "
        "Last column compares CE with the lowest control median per condition, a hindsight reference.",
        "",
        "| Group | " + " | ".join(controls) + " | CE vs fastest W/T/L |",
        "|---|" + "---:|" * (len(controls) + 1),
    ]
    domains = [(d, [r for r in rows if r["domain"] == d]) for d in t.w.SIZES]
    for label, group in [*_groups(rows), *domains, ("All", rows)]:
        comparisons = [min(_ratio(r, m) for m in controls) for r in group]
        cells = " | ".join(f"{_gm(group,m):.3f}" for m in controls)
        lines.append(f"| {label} | {cells} | {_tally(comparisons)} |")

    lines += ["", "The extremes below compare CE with first-visit promotion.", ""]
    ordered = sorted(rows, key=lambda r: _ratio(r, "once"))
    for label, r in (("Lowest", ordered[0]), ("Highest", ordered[-1])):
        lines.append(f'- {label} once / CE ratio was {_ratio(r, "once"):.3f} '
                     f'for {r["domain"]} / {r["regime"]} / {r["budget"]}, seed {r["seed"]}.')
    return lines


def _costs(records):
    lines = [
        "## What the second visit changes",
        "",
        "Each group sums six conditions, 48 tables. Counts compare CE with once. "
        "Peak entries are the largest single dictionary in each method. "
        "The price column asks how much one insertion attempt must cost relative to a scan visit "
        "for CE to win if one probe costs one visit. It excludes loop overhead and allocation effects.",
        "",
        "| Group | Extra visits | Writes saved | Probes saved | Required write / visit | Peak CE / once / answers |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for label, rows in _groups(records):
        delta = [sum(r["work"]["ce"][i] - r["work"]["once"][i] for r in rows)
                 for i in range(3)]
        extra, writes, probes = delta[0], -delta[1], -delta[2]
        peaks = " / ".join(str(max(r["work"][m][3] for r in rows))
                           for m in ("ce", "once", "answers"))
        price = f"> {(extra-probes)/writes:.3f}" if writes else (
            "any" if extra < probes else "none")
        lines.append(f"| {label} | {extra:,} | {writes:,} | {probes:,} | {price} | {peaks} |")
    return lines


def render(first, second, *, synthetic=False):
    for r, version in ((first, [3, 13]), (second, [3, 15])):
        t.verify(r, synthetic=synthetic)
        info = r["host"]
        if not (info["python"][:2] == version and info["implementation"] == "cpython" and info["gil"]):
            raise ValueError("Expected regular CPython 3.13 and 3.15 in order")
    if any(first["host"][k] != second["host"][k] for k in ("platform", "machine")):
        raise ValueError("Expected matching recorded platforms")
    lines = [
        "# Independent prefix promotion comparison",
        "",
        "Each condition covers eight fresh ordered tables. Twelve measured passes follow one "
        "warm pass per method. A pass includes setup, all answers and index release. "
        "Each ratio uses two condition medians. Values above one favor CE. "
        "GM weights each paired condition equally. W/T/L counts strict CE wins, ties and losses. "
        "The two budgets reuse the same inputs. Results describe these synthetic conditions only.",
        "",
        "Reuse repeats six keys including a miss. Cold uses distinct present keys. Spike mixes "
        "31 early distinct hits with a miss. Pair contains two distinct misses. "
        "Full permits N entries and quarter permits N/4. See PLAN.md for controls and scope.",
        "",
        *_performance(first), "", *_performance(second), "", *_costs(first["trials"]),
    ]
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", nargs="*", type=Path)
    paths = p.parse_args().files or [HERE / "py313.json", HERE / "py315.json"]
    if len(paths) != 2:
        p.error("Supply two records, CPython 3.13 then 3.15")
    print(render(*(t.read(path) for path in paths)), end="")


if __name__ == "__main__":
    main()
