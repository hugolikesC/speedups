"""Validate all wide records, regenerate the selection and compare complete medians."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import confirm
from confirm import t, wide as w
from sequence_report import ms, table

GROUPS = ("sealed", "test", "project", "development")
VERSIONS = ("313", "315")


def ratio(value):
    return f"{value:.3f}×"


def summary(values, target, baseline):
    tested, control = [sum(r[m] for r in values) for m in (target, baseline)]
    ratios = [r[baseline] / r[target] for r in values]
    return [target, baseline, ms(tested), ms(control), ratio(control/tested),
            sum(r > 1 for r in ratios), sum(r < 1 for r in ratios),
            ratio(min(ratios)), ratio(max(ratios))]


def records():
    paired = {}
    with confirm.extend():
        for group in GROUPS:
            for v in VERSIONS:
                filename = f"{group}-{v}.json"
                data = w.verify(t.read(HERE / filename))
                t.need(data["stage"] == group and data["python"].startswith("3." + v[1:] + "."),
                       filename)
                decision = data["choice"] if group != "development" else w.decision("sealed")
                t.need(decision["selected"] == "D", "choice")
                if filename == "development-313.json":
                    t.need(t.wire(w.choose(data)) == t.wire(decision), "selection")
                meta = {key: item["info"] for key, item in data["cases"].items()}
                t.need(t.wire(meta) == paired.setdefault(group, t.wire(meta)), "runtime agreement")
                for info in meta.values():
                    calls = info["calls"]
                    t.need(calls["D"] == calls["Masked"], "same folded mask")
                    if "work" in info:
                        work = info["work"]
                        t.need(calls["B"] == calls["E"] == work["exact_calls"] and
                               calls["Masked"] == work["modulo_calls"] and
                               work["modulo_calls"] - work["exact_calls"] ==
                               work["modulo_extra_calls"], "collision totals")
                yield group, v, filename, data, meta, w.times(data)


def main():
    print("# Checked native queries over wide programs\n")
    print("The [decision](CHOICE.md) used 50 known streams and fixed D. The "
          "[resumption](RESUMPTION.md) added three [applications](sealed/README.md) from "
          "one contributor with two seeds apiece. These six streams are called sealed "
          "below. Test refers to the 22 publicly archived programs and seeds, project to "
          "one [review pane](H/README.md) and development to the 50 earlier streams. "
          "Only sealed was held back through selection.\n")
    print("NativeDirect discards its memo on an effective input change. Masked is the "
          "released C engine. D changes storage and preserves Masked's dependency logic. "
          "A, B and E are exploratory checked alternatives. Trusted is Python with input "
          "guarantees supplied by the caller. Control is the specialist on the wider "
          "groups. In development that column mixes checked Python and program-specific "
          "methods and has no single baseline interpretation.\n")
    print("Start with extensions loaded. Each measurement includes a new engine, complete "
          "ordered answers after edits and release. Keep replies live until timing stops. "
          "Check values and types outside timing. Discard one warmup, use eight balanced "
          "passes and add the per-stream medians in ms. Both CPython versions ran on one "
          "arm64 Mac. A ratio above one favors Method. Wins and losses require strict "
          "inequalities. Min and max are individual stream ratios.\n")
    sizes, totals, contrasts, calls, missed, builds, details = [], [], [], [], [], [], []
    for group, v, filename, data, meta, rows in records():
        label = f"[{data['python']}]({filename})"
        if v == "313":
            sizes.append([group, len(meta), *(f"{sum(i[k] for i in meta.values()):,}"
                                             for k in ("frames", "requests", "writes"))])
            body = [sum(i["calls"][m] for i in meta.values()) for m in w.METHODS[:-1]]
            calls.append([group, *(f"{n:,}" for n in body)])
            if group != "development":
                for key, info in sorted(meta.items()):
                    work = info["work"]
                    missed.append([key, info["inputs"], info["questions"], info["requests"],
                                   *(f"{work[k]:,}" for k in ("exact_calls", "modulo_calls",
                                                               "mixed_calls", "modulo_extra_calls"))])
        sums = [sum(r[m] for r in rows.values()) for m in w.METHODS]
        totals.append([group, label, *(ms(n) for n in sums)])
        for method in w.native.SOURCES:
            build = data["builds"][method]
            builds.append([group, data["python"], method, ms(build["build_ns"]), ms(build["load_ns"])])
        pairs = [("Masked", "NativeDirect"), ("Masked", "Trusted"), ("D", "Masked"),
                 ("D", "NativeDirect"), ("D", "Trusted"), ("A", "Masked"),
                 ("B", "Masked"), ("E", "Masked")]
        if group != "development":
            pairs.extend((m, "Control") for m in ("Masked", "D", "B", "E"))
        for method, base in pairs:
            contrasts.append([group, data["python"], *summary(rows.values(), method, base)])
        details.extend([data["python"], key, *(ms(r[m]) for m in w.METHODS)]
                       for key, r in sorted(rows.items()))
    table(["Group", "Streams", "Batches", "Requests", "Submitted edits"], sizes)
    print("## Sums of medians in milliseconds\n")
    table(["Group", "Recording", *w.METHODS], totals)
    print("## Comparisons and losses\n")
    table(["Group", "CPython", "Method", "Baseline", "Method ms", "Base ms", "Ratio",
           "Wins", "Losses", "Min", "Max"], contrasts)
    print("## Calculation calls outside timing\n")
    print("Calls count actual entries to the supplied calculation, including nested ones. "
          "The specialists may bypass that function. Both runtimes gave identical counts. "
          "The [collision analysis](C/README.md) independently models exact dependencies "
          "and two folds to 1,024 lanes. Extra counts the excess calls under the released "
          "fold. B and E matched exact counts in these programs. B can fold again when "
          "the input count exceeds 16,384. The mixed fold is an offline diagnostic.\n")
    table(["Group", *w.METHODS[:-1]], calls)
    table(["Stream", "Inputs", "Questions", "Requests", "Exact", "Modulo", "Mixed", "Extra"], missed)
    print("## Full stream medians in milliseconds\n")
    table(["CPython", "Stream", *w.METHODS], details)
    print("## Compilation and loading outside timing\n")
    table(["Group", "CPython", "Method", "Build ms", "Load ms"], builds)


if __name__ == "__main__":
    main()
