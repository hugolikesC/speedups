"""Reweight the recorded direct and wrapper times at two measured input sizes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from timing import COUNT, MODES, plan
from cohort import GROUPS, NAMES, PANEL, PANELS, SIZES, members


FILES = {
    ("313", 1): "db930048dec882103867664c3e2df3a983b39e8a8e0e1ff9385ce493e304872b",
    ("313", 2): "18f6735c92977cc049e4614efb69ca00b9c19f1f96adfe123b590f7626d13438",
    ("315", 1): "8d852cec2ffc8985054154f6d8cf30acb8429eb9a4d446e864948d647edeedcf",
    ("315", 2): "4f28cb99670beda4fb1117fad7a145fc6598f050fe99cc70238b029af27771f8",
}


def read():
    """Recover method order from the study recorder. No new timings."""
    chosen = members()
    assert len(chosen) == len(set(chosen)) == 31
    result = []
    for (version, turn), digest in FILES.items():
        raw = (HERE / "measurements" / f"counts-{version}-{turn}.jsonl").read_bytes()
        assert sha256(raw).hexdigest() == digest
        header, *rows = map(json.loads, raw.splitlines())
        assert header["turn"] == turn and header["python"].startswith("3." + version[1:] + ".")
        expected = [(m, *job) for m in MODES for job in plan(turn, m, chosen)]
        assert len(rows) == len(expected) == 892
        times, labels = {}, {}
        for (m, g, k, n, seq), (recorded, tag, branch, ns) in zip(expected, rows):
            assert recorded == m and tag[:3] == [g, k, n]
            assert labels.setdefault((g, k, n), (tag, branch)) == (tag, branch)
            assert len(seq) == len(ns) == 3 * COUNT[m]
            assert all(type(x) is int and x > 0 for x in ns)
            assert all(seq.count(j) == COUNT[m] for j in range(3))
            batch = times.setdefault((m, n), {})
            assert (g, k) not in batch
            batch[g, k] = tuple(median(t for t, j in zip(ns, seq) if j == i) for i in range(3))
        assert len(labels) == 768
        result.append((header["python"], turn, times))
    return chosen, result


def totals(times, mode, keys):
    return [[sum(times[mode, n][key][j] for key in keys) for j in range(3)] for n in SIZES]


def panels(chosen):
    all_jobs = [(g, k) for g in GROUPS for k in NAMES]
    yield "All cases", "call", all_jobs
    for mode in MODES:
        yield "Same 31", mode, chosen
    for group in PANELS:
        yield group, "call", [key for key in all_jobs if PANEL[key[0]] == group]
    for group in GROUPS:
        yield group, "call", [key for key in all_jobs if key[0] == group]


def target(ends, method, tenths):
    """First whole percentage giving direct time / wrapper time above the target."""
    a, b = (10*r[0] - tenths*r[method] for r in ends)
    # Every measured group lost at the small endpoint. The margin is affine.
    assert a <= 0
    if b <= 0:
        return None
    return (100 * -a) // (b - a) + 1


def first_all(rows, method, tenths):
    limits = [target(pair, method, tenths) for pair in rows]
    share = None if None in limits else max(limits)

    def passes(p):
        for small, large in rows:
            direct = (100-p)*small[0] + p*large[0]
            wrapper = (100-p)*small[method] + p*large[method]
            if 10*direct <= tenths*wrapper:
                return False
        return True

    # Compare the exact result with an exhaustive search, including ties.
    assert [p for p in range(101) if passes(p)] == ([] if share is None else list(range(share, 101)))
    return share


def bundle():
    chosen, records = read()
    items = []
    for name, mode, keys in panels(chosen):
        assert len(keys) == len(set(keys))
        values = [totals(t, mode, keys) for _, _, t in records]
        wins = [[sum(t[mode, n][k][0] > t[mode, n][k][2] for k in keys)
                 for n in SIZES] for _, _, t in records]
        always = [sum(all(t[mode, n][k][0] > t[mode, n][k][2] for _, _, t in records)
                      for k in keys) for n in SIZES]
        limits = [first_all(values, j, c) for j in (1, 2) for c in (10, 11)]
        items.append(dict(name=name, mode=mode, count=len(keys), sums=values, wins=wins,
                          always=always, limits=limits))
    assert len(items) == 23
    # Check that the 16 groups and the three bigger panels reconstruct the totals.
    whole = items[0]["sums"]
    for parts in (items[4:7], items[7:]):
        assert sum(row["count"] for row in parts) == 384
        for i, pair in enumerate(whole):
            for n, amounts in enumerate(pair):
                for j, value in enumerate(amounts):
                    assert sum(row["sums"][i][n][j] for row in parts) == value
    omitted = {}
    for row in items[7:]:
        rest = [[[v - row["sums"][i][n][j] for j, v in enumerate(amounts)]
                 for n, amounts in enumerate(pair)] for i, pair in enumerate(whole)]
        omitted[row["name"]] = [first_all(rest, 2, c) for c in (10, 11)]
    assert items[0]["limits"] == [36, 41, 29, 34] and items[0]["always"] == [0, 145]
    assert all(row["limits"] == [None]*4 for row in items[1:4])
    assert [min(x) for x in zip(*omitted.values())] == [26, 31]
    assert [max(x) for x in zip(*omitted.values())] == [32, 39]
    return dict(passes=[[v, t] for v, t, _ in records], items=items, omitted=omitted)


def percentage(n):
    return "—" if n is None else f"{n}%"


def ratio(row, p, index):
    values = [((100-p)*s[0]+p*l[0]) / ((100-p)*s[index]+p*l[index]) for s, l in row["sums"]]
    return f"{min(values):.4f}–{max(values):.4f}×"


def report(data):
    labels = {"call": "Ready", "empty": "Empty bytecode", "prepared": "Prepared bytecode"}
    items = data["items"]
    lines = [
        "# How often does the larger request need to occur?", "",
        "On the 384 cases with imports ready, the first whole percentage of larger requests "
        "at which the wrapper beat direct Python in every pass fell from **36% with 0.43 to 29% with 0.44**. "
        "At 30%, the two Python 3.15 passes switch from favouring direct Python to favouring the wrapper. "
        "The two Python 3.13 passes already favoured 0.43.", "",
        "This is a calculation from the [corrected observations](measurements), added after the "
        "[original comparison](../RESULTS.md). It describes this mix on one Apple Silicon Mac. "
        "It estimates neither a universal cutoff nor the time for an intermediate input size.", "",
        "[Download the interactive chart](https://github.com/hugolikesC/speedups/releases/download/"
        "galaxy-v2.3.0/First-answer-mix.html) · [Chart source](mix.html) · [Reproduce the calculation](mix.py) · "
        "[Timing tables](TABLES.md) · [Launch selection](SUBSET.md)", "",
        "## With imports ready", "",
        "Each request has nominal size 8 or 4,096. Give every case equal weight within each size. "
        "Each column shows the lowest and highest ratio across four passes. A ratio above one "
        "means the wrapper used less total time. No new timings were taken.", "",
        "| Requests at 4,096 | Direct / 0.43 | Direct / 0.44 |",
        "| ---: | ---: | ---: |",
    ]
    for p in (0, 10, 20, 28, 29, 30, 33, 34, 35, 36, 50, 100):
        lines.append(f"| {p}% | {ratio(items[0], p, 1)} | {ratio(items[0], p, 2)} |")
    lines += [
        "", "At size eight, direct Python won every individual comparison. At 4,096 the 0.44 "
        "wrapper won 162 to 214 of 384 cases per pass. Only **145 of 384** beat direct Python "
        "in all four passes at that size. A few expensive computations can outweigh many losses. "
        "The larger jobs used the arithmetic shortcuts already present in 0.43.", "",
        "## The same 31 programs at three boundaries", "",
        "To separate the effect of launching Python from the choice of programs, keep exactly the "
        "[31 programs selected earlier](SUBSET.md), including their original arguments. The first "
        "row uses only their records from the 384-case panel. Each interval spans all four passes.", "",
        "| Boundary | Direct / 0.44 at 8 | Direct / 0.44 at 4,096 | Individual wins at 4,096 |",
        "| --- | ---: | ---: | ---: |",
    ]
    for item in items[1:4]:
        wins = [row[1] for row in item["wins"]]
        w = str(min(wins)) if min(wins) == max(wins) else f"{min(wins)}–{max(wins)}"
        lines.append(f'| {labels[item["mode"]]} | {ratio(item, 0, 2)} | {ratio(item, 100, 2)} | {w} of 31 |')
    lines += [
        "", "With imports ready, the larger requests favoured the wrapper on 3.13 and direct "
        "Python on 3.15. From launch through exit, direct Python had the lower total time at both "
        "sizes in every pass, so every mixture also favours direct Python. Individual wins still "
        "occurred. The 31 programs were selected to study planning costs. These launches do not "
        "measure the other 353 cases.", "",
        "## How sensitive is the result to the examples?", "",
        "Remove one of the 16 groups at a time. Across the 16 resulting sets of 360 cases, the "
        "first whole share at which 0.44 won every pass varied from **26% to 32%**. Requiring "
        "a direct-to-wrapper time ratio above 1.10 moved the range to **31% to 39%**. "
        "These are sensitivity checks on the same records, not independent replications.", "",
        "Each cell gives the first whole percentage at which every pass clears the stated ratio. "
        "A dash means at least one pass never cleared it. The first four rows aggregate different "
        "sets of cases. The final column removes only the named group from the full set.", "",
        "| Group with imports ready | Cases | 0.43 > 1 | 0.43 > 1.10 | 0.44 > 1 | 0.44 > 1.10 | 0.44 > 1 with group removed |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for item in [items[0], *items[4:]]:
        name = item["name"]
        omit = percentage(data["omitted"][name][0]) if name in data["omitted"] else "n/a"
        title = f"[{name}](../../{GROUPS[name]})" if name in GROUPS else name
        cells = " | ".join(map(percentage, item["limits"]))
        lines.append(f'| {title} | {item["count"]} | {cells} | {omit} |')
    lines += [
        "", "## Arithmetic and scope", "",
        "For each method and pass, take the median for each case at each size, then sum across cases. "
        "Call the two sums S and L. For p percent large requests the weighted time is "
        "`((100 − p) × S + p × L) / 100`. Divide the weighted direct time by the weighted wrapper "
        "time. For a strict comparison with 1.10, use `10 × direct > 11 × wrapper`. Equality does "
        "not qualify. The script solves the inequality and checks every integer share from zero to 100.", "",
        "The same probability of a large request applies to every case. This assumes independent "
        "first answers with the original timing boundaries and no reuse between jobs. An actual "
        "stream can change the frequency of functions, the benefit of caching and the costs of "
        "startup. Sizes describe generator inputs. Some functions visit many more points than others.", "",
        "The corrected study contains four passes over two argument seeds on CPython 3.13 and 3.15. "
        "There are nine observations per method and case with imports ready and three per launch "
        "condition. The earlier implementation with the fallback bug contributes no timings.", "",
        "From the source tree use `python3.13 -IBS -bb benchmarks/accelerator/ordinary-loops/"
        "single-count/corrected/mix.py verify`. The full [study replay](../RESULTS.md#reproduction) "
        "checks the answers and the original source inventory.", "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("write", "verify"))
    args = parser.parse_args()
    data = bundle()
    file = HERE / "mix.html"
    page = file.read_text(encoding="utf-8")
    marker = '<script type="application/json" id="measurements">'
    assert page.count(marker) == 1
    start = page.index(marker) + len(marker)
    end = page.index("</script>", start)
    payload = json.dumps(data, separators=(",", ":"))
    assert "<" not in payload
    expected = {file: page[:start] + payload + page[end:], HERE / "MIX.md": report(data)}
    for path, content in expected.items():
        if args.action == "write":
            path.write_bytes(content.encode("utf-8"))
        elif path.read_bytes() != content.encode("utf-8"):
            raise ValueError(f"Rebuild {path.name} from the corrected observations")
    print("Verified 23 panels, 16 group omissions and 101 integer shares in each comparison")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    main()
