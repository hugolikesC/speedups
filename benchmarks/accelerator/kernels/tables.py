"""Check the canonical records and render a Markdown summary."""
import argparse
from collections import Counter
from fractions import Fraction
from math import exp, fsum, log
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import engines
import protocol as p


def table(header, body):
    print("| " + " | ".join(header) + " |")
    print("|" + "---|"*len(header))
    for cells in body:
        print("| " + " | ".join(map(str, cells)) + " |")
    print()


def gm(values):
    return exp(fsum(map(log, values))/len(values))


def factors(values):
    return f"{gm(values):.3f}×"


def ratios(data, code, column=0, control=None, group=None):
    out = []
    for job, row in data["entries"][code]["jobs"].items():
        if group is None or group in job.split("/")[:2]:
            times = p.median(row, column)
            out.append(p.ratio(times) if control is None else Fraction(times[control], times[2]))
    return out


def paired(records, code, **kwargs):
    return " / ".join(factors(ratios(data, code, **kwargs)) for data in records)


def score(values):
    return f"{sum(x > 1 for x in values)}–{values.count(1)}–{sum(x < 1 for x in values)}"


def rates(records, failed):
    def detail(row):
        return " ".join(row.get(k, "") for k in ("status", "where", "reason")).strip()

    return [[code]+[detail(data["entries"][code]) for data in records] for code in failed]


def phase(records, chosen):
    dev = records[0]["phase"] == "dev"
    heading = "Development" if dev else "Fresh confirmation"
    order = p.ranking(records)
    issued = records[0]["sequence"]
    missing = [c for c in issued if c not in order]
    panel = records[0]["panel"]
    n = sum(x["inputs"] for x in panel.values())
    print(f"## {heading}\n")
    print(f"{len(order)} of {len(issued)} completed all {len(panel)} streams on both builds. "
          f"Each full panel presents {n:,} input positions to each method per pass.\n")
    if missing:
        table(["Excluded from ranking", *p.BUILDS], rates(records, missing))
    if not order:
        print("No complete comparison remains.\n")
        return
    rows = []
    for i, code in enumerate(order):
        rv = [x for data in records for x in ratios(data, code)]
        label = f"**{code}**" if code in chosen and dev else code
        rows.append((i+1, label, paired(records, code), paired(records, code, column=1),
                     score(rv), f"{float(min(rv)):.3f}×"))
    if dev:
        print("Bold entries advance under the frozen rule.\n")
    table(["Rank", "Kernel", "Full GM", "First GM", "W–T–L", "Worst full"], rows)
    focus = chosen if dev else order
    print("### Controls and cumulative cost\n")
    print("Totals sum the full-stream medians in milliseconds across the panel. "
          "The two controls run afresh for every kernel. Each row has its own matched times.\n")
    rows = []
    for code in focus:
        for tag, data in zip(p.BUILDS, records):
            values = [p.median(r) for r in data["entries"][code]["jobs"].values()]
            totals = [f"{sum(t[i] for t in values)/2e6:.3f}" for i in range(3)]
            rows.append([code, tag, *totals, factors(ratios(data, code, control=0)),
                         factors(ratios(data, code, control=1)), score(ratios(data, code))])
    table(["Kernel", "Python", "Direct ms", "Bounded ms", "Kernel ms",
           "Direct GM", "Bounded GM", "W–T–L"], rows)
    modes = list(engines.MODES)
    profiles = sorted({name.split("/")[1] for name in panel})
    print("### Full ratios by mode and load\n")
    for groups in (modes, profiles):
        table(["Kernel", *groups], [[code]+[paired(records, code, group=v)
                                            for v in groups] for code in focus])
    lead = order[0]
    print(f"### Costs and counterexamples for {lead}\n")
    print(f"{lead} has the strongest lower full GM here. Compute the gain again for the intended "
          "stream before adopting it. Values below one mark slower groups. Check the first GM "
          "for a short session and the worst observed full loss for workloads with tight budgets.\n")
    rows = []
    for group in profiles:
        worst = min((p.ratio(p.median(row)), tag, job, p.median(row))
                    for tag, data in zip(p.BUILDS, records)
                    for job, row in data["entries"][lead]["jobs"].items()
                    if job.split("/")[1] == group)
        r, tag, name, times = worst
        extra = (times[2]-min(times[:2]))/2000
        rows.append([group, paired(records, lead, group=group, column=1), name, tag,
                     f"{float(r):.3f}×", f"{extra:+.2f}"])
    table(["Profile", "First GM", "Lowest full case", "Python", "Full", "Δ µs"], rows)
    losses = [value for data in records for value in ratios(data, lead) if value < 1]
    if losses:
        print(f"{lead} loses to a control on {len(losses)} of {len(panel)*2} paired full calls. "
              f"The largest median cost increase is {float(1/min(losses)-1):.1%}. "
              "A positive Δ gives the extra full-stream microseconds in that row.\n")
    else:
        print("No full loss here. A negative Δ gives saved full-stream microseconds in that row.\n")


def report(base, development_only):
    lock = p.locked(base)
    admission = p.registered(lock)
    dev, decision = p.decision(lock, admission)
    confirmed = None
    if not development_only:
        confirmed = p.pair([p.HERE/"confirm313.json", p.HERE/"confirm315.json"],
                           lock, admission, decision)
    counts = Counter(row["status"] for row in admission["entries"].values())
    eligible = counts["eligible"]
    print("# Online kernel screen\n")
    print(f"**Admission** {eligible}/{len(p.CODES)} ({eligible/len(p.CODES):.1%}) passed. "
          f"{counts['failed']} failed, {counts['missing']} missing, {counts['excluded']} excluded. "
          "Admission includes answer and mutation checks and finite reuse probes. "
          "It cannot certify every cache bound or future input.\n")
    print("**Frozen finalists** " + ", ".join(decision["codes"]) + ". "
          "Mode leaders in selection order were " +
          ", ".join(f"{m} {decision['champions'][m]}" for m in engines.MODES) + ".\n")
    print("Each split cell shows 3.13 / 3.15. Full measures construction through synchronous release. "
          "First ends after the first reply. GM is the equal-stream geometric mean of the faster "
          "control median divided by the kernel median unless a particular control is named. "
          "Larger is better. W–T–L counts exact full wins, ties and losses against the faster "
          "control. Ranking uses the lower full GM across builds before rounding.\n")
    if confirmed:
        print("Fresh rankings describe the selected entries on these particular streams. "
              "The design reuses four modes, with separate callbacks, input ranges and profiles. "
              "No estimate covers all Python programs or machines.\n")
        phase(confirmed, decision["codes"])
    phase(dev, decision["codes"])
    names = ["sources", "admission", "dev313", "dev315", "selection"]
    if confirmed:
        names += ["confirm313", "confirm315"]
    print("[Plan](PLAN.md) · [Commands](README.md) · " +
          " · ".join(f"[{name}]({name}.json)" for name in names))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entries", type=Path, default=p.HERE/"entries")
    parser.add_argument("--development", action="store_true")
    parser.add_argument("--check", type=Path)
    args = parser.parse_args(argv)
    if args.check is None:
        report(args.entries, args.development)
    else:
        from contextlib import redirect_stdout
        from io import StringIO
        with redirect_stdout(StringIO()) as stream:
            report(args.entries, args.development)
        if stream.getvalue().encode("utf-8") != args.check.read_bytes():
            raise ValueError("stale report")
        print("report verified")


if __name__ == "__main__":
    main()
