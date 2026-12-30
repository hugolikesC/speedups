"""Regenerate identical portable and native summary tables from raw observations."""
import argparse
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import driver as p


def counts(records, reference, selected):
    comparisons = [(m[reference], m[selected]) for m in records.values()]
    w = sum(v > t for v, t in comparisons)
    l = sum(v < t for v, t in comparisons)
    return f"{w} / {len(records) - w - l} / {l}"


def values(methods, data, version, n):
    observations = {code: {name: median(m[name]) for name in methods}
                    for (code, size), m in data[version].items() if size == n}
    assert len(observations) == 72
    totals = {tag: sum(row[tag] for row in observations.values()) for tag in methods}
    return observations, totals


def render(native=False):
    if native:
        sys.path.insert(0, str(HERE.parent / "native-ties"))
        import experiment as study
        data = study.verify()
        methods, controls = study.ALL, study.PORTABLE
        limit = 1.25
        count = 16
        prefix = "../ties/"
    else:
        study = p
        data = p.verify_stage("confirmation")
        assert p.choose(p.verify_stage("development")) == p.read("choice.json")
        methods, controls = list(p.CONTROLS) + p.tags("confirmation"), list(p.CONTROLS)
        limit = 1.10
        count = 12
        prefix = ""
    choice = study.read("choice.json")
    selected = choice["selected"]
    cases = p.read("confirmation.json")
    checks = []
    for v in p.VERSIONS:
        _, totals = values(methods, data, v, 4096)
        checks.append(min(totals[name] for name in controls)/totals[selected])
    decision = "met" if min(checks) >= limit else "missed"
    lines = [
        "# " + ("Compiled ranking on 72 reserved jobs" if native else
                "Portable ranking on 72 reserved jobs"),
        "",
        f"**{selected} {decision} the {limit:.2f}× primary target.** The fastest fixed control "
        f"divided by {selected} gave {checks[0]:.4f}× and {checks[1]:.4f}× at 4,096 rows. "
        "Each build had to clear the target. The two builds used one Apple Silicon Mac.",
        "",
        f"[Plan](PLAN.md) · [Development choice](choice.json) · "
        f"[Schedules](confirmation.json) · [Python 3.13 observations](confirmation313.json) · "
        f"[Python 3.15 observations](confirmation315.json)",
        "",
        "The input and modules were already in memory. Each time covers a single function call "
        "including its setup, callbacks and output tuple. No stored answers were used. "
        "Startup, imports, generating inputs, checking the returned objects and dropping the result "
        "were outside the clock. Python and hardware state could warm. Every output matched by "
        "identity and position. These are designed synthetic applications.",
        "",
        f"Take the median of {count} rounds for each application. The totals below add all 72 "
        "medians, equally weighting one job from each application. Smaller times are better. "
        f"A ratio above 1 favors {selected}. Wins, ties and losses compare the selected method "
        "against each row using unrounded per-job medians. Hindsight picks a different control "
        "where useful, after seeing the times. It has no selection cost.",
        "",
        "The fixed controls are " + ", ".join(controls) + ". " +
        ("Radix competed with Chains in development and is shown as an additional comparison. "
         "It is outside the six-control target." if native else
         "The separate goal against Pairs was 1.20× on both builds at 4,096 rows."), "",
        "## Development", "",
        "The four columns show summed in-memory medians for 27 jobs, in milliseconds. "
        "The selection rule takes the product across columns. Dividing each by the "
        "corresponding Pairs total leaves the same ordering.", "",
        "| Method | 3.13 large | 3.13 small | 3.15 large | 3.15 small |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for label, totals in choice["twice_ns"].items():
        lines.append(f"| {label} | " + " | ".join(f"{x / 2e6:.4f}" for x in totals) + " |")
    lines += ["", "## Work done on the reserved inputs", "",
              "Secondary callback counts for one pass over all jobs. Each job contributes once. "
              "The last column includes every member of each primary tie touching the answer. "
              "The untimed work checks used instrumented callbacks.", "",
              "| Input size | Pairs | DC | Buckets and Runs | Rows in relevant ties |",
              "| ---: | ---: | ---: | ---: | ---: |"]
    for n in p.SIZES:
        rows = [j for j in cases["jobs"] if j["n"] == n]
        figures = [sum(j["calls"][key][1] for j in rows) for key in ("Pairs", "DC", "Buckets")]
        assert all(j["calls"]["Buckets"][1] == j["tied"] == j["calls"]["Runs"][1] for j in rows)
        lines.append(f"| {n:,} | " + " | ".join(f"{value:,}" for value in figures) +
                     f" | {sum(j['tied'] for j in rows):,} |")
    if native:
        lines += ["", "Chains and Radix both matched the final column exactly in separate checks."]
    lines += ["", "## Confirmation", ""]
    for n in p.SIZES:
        for v in p.VERSIONS:
            raw = study.read("confirmation" + v + ".json")
            t, totals = values(methods, data, v, n)
            chosen = totals[selected]
            fastest = min(controls, key=totals.get)
            hindsight = sum(min(m[tag] for tag in controls) for m in t.values())
            lines += [f"### {n:,} rows on CPython {raw['python']}", "",
                      f"Fastest fixed control **{fastest}**. Recorded process nice value {raw['nice']}.",
                      "", f"| Method | Total ms | Method / {selected} | Wins / ties / losses | Worst relative loss for {selected} |",
                      "| --- | ---: | ---: | ---: | --- |"]
            for ref in methods:
                worst = max(t, key=lambda c: t[c][selected] / t[c][ref])
                loss = t[worst][selected] / t[worst][ref]
                details = f"{worst}, {loss:.4f}× the time" if loss > 1 else "None"
                row = f"| {ref} | {totals[ref]/1e6:.5f} |"
                if ref == selected:
                    lines.append(row + " 1 | — | — |")
                else:
                    lines.append(row + f" {totals[ref]/chosen:.5f}× | {counts(t, ref, selected)} | {details} |")
            lines += [f"| Hindsight | {hindsight/1e6:.5f} | {hindsight/chosen:.5f}× | — | — |", ""]
            worst = max(t, key=lambda c: t[c][selected] - t[c][fastest])
            gap = (t[worst][selected] - t[worst][fastest])/1e6
            if gap > 0:
                lines += [f"Largest absolute delay against {fastest} was {gap:.6f} ms for "
                          f"[{worst}]({prefix}cases/confirmation/{worst}.py).", ""]
    lines += ["## Each application", "",
              "The fixed order below matches the archived jobs. Timings are medians in microseconds. "
              "All denotes a full request. Select a code to inspect the generator and key functions.", ""]
    for n in p.SIZES:
        for v in p.VERSIONS:
            t, _ = values(methods, data, v, n)
            lines += [f"### {n:,} rows on {study.read('confirmation' + v + '.json')['python']}", "",
                      "| Code | Request | " + " | ".join(methods) + " | Application |",
                      "| --- | ---: | " + "---: | " * len(methods) + "--- |"]
            for row in cases["jobs"]:
                if row["n"] != n:
                    continue
                code = row["letter"]
                title = cases["cases"][code][0].replace("|", "\\|")
                count = row["limit"] if row["limit"] is not None else "All"
                nums = " | ".join(f"{t[code][name]/1e3:.3f}" for name in methods)
                lines.append(f"| [{code}]({prefix}cases/confirmation/{code}.py) | {count} | {nums} | {title} |")
            lines.append("")
    return "\n".join(lines)


def main(native=False):
    if not __debug__:
        raise SystemExit("Assertions are required")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    body = render(native).encode()
    if args.check is None:
        sys.stdout.buffer.write(body)
    elif args.check.read_bytes() != body:
        raise SystemExit("Published tables differ")
    else:
        print("Regenerated tables match the saved file")


if __name__ == "__main__":
    main()
