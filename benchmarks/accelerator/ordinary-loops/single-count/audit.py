"""Replay the decisions and regenerate the count study without a clock."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and sys.argv[1:] == ["verify"]:
    from runpy import run_path
    run_path(str(HERE.parent / "release043/replay.py"))["replay"](__file__)

sys.path.insert(0, str(HERE))
import timing
from timing import VERSIONS, TURNS, MODES
from cohort import readers, members, PANEL, PANELS, GROUPS, SIZES
from check_count import checks

PASSES = [(v, t) for v in VERSIONS for t in TURNS]
LABEL = dict(call="Imported", empty="Empty", prepared="Prepared")


def collect(engines):
    families, versions = {}, {}
    subset = members()
    for mode in MODES:
        assert [(g, k, n, seq[::-1]) for g, k, n, seq in reversed(timing.plan(1, mode, subset))
                ] == timing.plan(2, mode, subset)
    for turn in TURNS:
        expected = timing.reference(engines, turn)
        for version in VERSIONS:
            build, rows = timing.replay(version, turn, subset, expected)
            assert build == versions.setdefault(version, build)
            for (mode, g, k, n), row in rows.items():
                groups = (PANEL[g], "All", g) if mode == "call" else ("Selected",)
                for name in groups:
                    batches = families.setdefault((mode, name, n), {})
                    batch = batches.setdefault((version, turn), {})
                    assert (g, k) not in batch
                    batch[g, k] = row
                if mode != "call":
                    assert row[1:] == rows["call", g, k, n][1:]
    counts = {"All": 384, "Selected": 31, **dict(zip(PANELS, (192, 120, 72), strict=True))}
    assert len(families) == 44
    for (_, name, _), jobs in families.items():
        assert set(jobs) == set(PASSES) and all(len(b) == counts.get(name, 24) for b in jobs.values())
    return versions, families


def total(batch, i):
    return sum(row[0][i] for row in batch.values())


def ratio(batch, i):
    return total(batch, i) / total(batch, 2)


def gain(batches, control):
    return all(10*total(b, control) > 11*total(b, 2) for b in batches.values())


def loss(batches, control):
    return any(11*total(b, control) < 10*total(b, 2) for b in batches.values())


def decision(batches, i):
    return "Gain" if gain(batches, i) else "Loss flag" if loss(batches, i) else "Mixed or small"


def interval(batches, i):
    values = [ratio(b, i) for b in batches.values()]
    return f"{min(values):.4f}–{max(values):.4f}×"


def counts(batch):
    plans = sum(old == "plan" for _, old, _, _ in batch.values())
    saved = sum(short for _, _, short, _ in batch.values())
    replacements = sum(method != "original" for _, _, _, method in batch.values())
    return plans, saved, replacements


def extremes(batch, control):
    signs = [(r[control] > r[2]) - (r[control] < r[2]) for r, _, _, _ in batch.values()]
    split = "/".join(str(signs.count(j)) for j in (1, 0, -1))
    worst, group, key = min((r[control] / r[2], g, k) for (g, k), (r, _, _, _) in batch.items())
    return f"{split} | {worst:.4f}× ({group} {key})"


def panels():
    for name in (*PANELS, "All"):
        for n in SIZES:
            yield "call", name, n
    for mode in ("empty", "prepared"):
        for n in SIZES:
            yield mode, "Selected", n


def label(mode, group, n):
    return f"{LABEL[mode]} | {group} | {n:,}"


def tables(versions, families):
    small = all(gain(families["call", g, 8], 1) for g in PANELS[:2])
    limits = not any(loss(families[item], 1) for item in panels())
    lines = [
        "# Recognising loops with one count", "",
        "For each pass sum the per-program medians. Ratios divide this sum for a control by the "
        "same sum for the trial. Values above one favour the trial. An interval spans all four passes. "
        "A gain requires a ratio above 1.10 on every pass. One ratio below 1/1.10 triggers a loss flag. "
        "Comparisons use the integer totals before rounding.", "",
        f"The two required small-input comparisons **{'passed' if small else 'failed'}**. "
        f"The cost limit across panels **{'passed' if limits else 'failed'}**. "
        "See the [precommitted rule](PLAN.md). These decisions apply only to comparisons with 0.43.", "",
        "Saved counts calls that would have reached the planner and now call the original function sooner. "
        "Selected is the fixed [31-program launch subset](SUBSET.md). The All panel includes three groups "
        "from the earlier short-span comparison, with the endpoint programs counted once at each origin.", "",
        "| Boundary | Panel | Size | Cases | Saved | Direct / trial | vs direct | 0.43 / trial | vs 0.43 |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- |",
    ]
    for item in panels():
        batches = families[item]
        saved = [counts(b)[1] for b in batches.values()]
        size = len(next(iter(batches.values())))
        row = f"| {label(*item)} | {size} | {min(saved)}–{max(saved)} |"
        for i in (0, 1):
            row += f" {interval(batches, i)} | {decision(batches, i)} |"
        lines.append(row)
    lines.extend([
        "", "## Timings in microseconds", "",
        "Times are the mean per-program medians. Reads counts 0.43's calls to the planner. "
        "Shortcuts counts arithmetic replacements on both readers. Each comparison gives faster, "
        "tied and slower counts for the trial, followed by the lowest individual control/trial ratio.", "",
        "| Boundary | Panel | Size | Python | Pass | Reads | Saved | Shortcuts | Direct µs | 0.43 µs | Trial µs | Direct / trial | vs direct | Worst | 0.43 / trial | vs 0.43 | Worst |",
        "| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | --- | --- |",
    ])
    for item in panels():
        for v, t in PASSES:
            batch = families[item][v, t]
            reads, saved, shortcuts = counts(batch)
            row = f"| {label(*item)} | {versions[v]} | {t} | {reads} | {saved} | {shortcuts} |"
            for i in range(3):
                row += f" {total(batch, i)/len(batch)/1000:.3f} |"
            for i in (0, 1):
                row += f" {ratio(batch, i):.4f}× | {extremes(batch, i)} |"
            lines.append(row)
    lines.extend([
        "", "## Calls where the extra test changed the path", "",
        "This descriptive split was added after seeing the results. It cannot predict a hit rate in "
        "a new program. It separates newly intercepted calls from the remainder of the 384 size-eight "
        "cases. All three times are mean per-program medians in microseconds.", "",
        "| Python | Pass | New early exit | Cases | Direct µs | 0.43 µs | Trial µs | Direct / trial | 0.43 / trial |",
        "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for hit in (True, False):
        for v, t in PASSES:
            group = families["call", "All", 8][v, t]
            part = {key: r for key, r in group.items() if r[2] == hit}
            row = f"| {versions[v]} | {t} | {'Yes' if hit else 'No'} | {len(part)} |"
            for i in range(3):
                row += f" {total(part, i)/len(part)/1000:.3f} |"
            lines.append(row + f" {ratio(part, 0):.4f}× | {ratio(part, 1):.4f}× |")
    lines.extend([
        "", "## Each in-memory group", "",
        "These descriptive groups have 24 jobs each. Individual group results can differ from "
        "the totals used for the panel decision.", "",
        "| Panel | Group | Size | Saved | Direct / trial | 0.43 / trial |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ])
    for g, folder in GROUPS.items():
        for n in SIZES:
            batches = families["call", g, n]
            saved = [counts(b)[1] for b in batches.values()]
            lines.append(f"| {PANEL[g]} | [{g}](../{folder}) | {n:,} | {min(saved)}–{max(saved)} | "
                         f"{interval(batches, 0)} | {interval(batches, 1)} |")
    return "\n".join(lines) + "\n"


def subset_table(families):
    lines = [
        "# Selected launch programs", "",
        "The [previous study](../small-spans/MISSES.md) found these 31 cases after its first "
        "CPython 3.13 pass. They had a single range with a named argument and still required analysis. "
        "The new study uses different seeds. All 31 remain in the timings regardless of the new decision.", "",
        "The fractions count early returns and arithmetic shortcuts across four passes. "
        "The final columns compare each program with 0.43 at size eight from launch to exit.", "",
        "| Group | Program | New early returns at 8 | Shortcuts at 4,096 | Empty bytecode | Prepared bytecode |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for g, k in members():
        small = families["empty", "Selected", 8]
        large = families["empty", "Selected", 4096]
        hits = sum(batch[g, k][2] for batch in small.values())
        shortcuts = sum(batch[g, k][3] != "original" for batch in large.values())
        row = f"| {g} | [{k}](../{GROUPS[g]}/{k}/workload.py) | {hits}/4 | {shortcuts}/4 |"
        for mode in ("empty", "prepared"):
            jobs = families[mode, "Selected", 8]
            row += " " + interval({p: {(g, k): b[g, k]} for p, b in jobs.items()}, 1) + " |"
        lines.append(row)
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("write", "verify"))
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        engines = readers(Path(temp))
        checks(engines)
        versions, families = collect(engines)
    for name, content in (("TABLES.md", tables(versions, families)),
                          ("SUBSET.md", subset_table(families))):
        # The repeat is published one directory below the original
        # study. Preserve the correct link targets in the rendered tables.
        from hashlib import sha256
        if sha256((HERE / "count.py").read_bytes()).hexdigest() == (
                "93faa519b9134e65664ebfa5b576a4ec6f3d4eca3ba87ebf484a6f8cfdf62712"):
            content = content.replace("](../", "](../../")
        target = HERE / name
        if args.action == "write":
            target.write_text(content, encoding="utf-8")
        else:
            assert target.read_text(encoding="utf-8") == content
    print("Verified 82,944 in-memory calls and 4,464 launch timings")
