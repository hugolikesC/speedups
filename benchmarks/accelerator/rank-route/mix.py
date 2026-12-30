"""After-the-fact checks of how sensitive the aggregate ranking result is."""

import argparse
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from driver import CODES, CONTROLS, METHODS, VERSIONS, read, verify
from tables import twice


def room(fast, full, gain):
    """Solve every baseline(p) >= gain * automatic(p) over a common mix p."""
    low, high = Fraction(0), Fraction(1)
    for m in CONTROLS:
        a = fast[m] - gain * fast["Automatic"]
        b = full[m] - gain * full["Automatic"]
        if b > a:
            low = max(low, -a / (b - a))
        elif b < a:
            high = min(high, a / (a - b))
        elif a < 0:
            return None
    if low > high:
        return None
    for p in (low, (low + high) / 2, high):
        mix = {m: (1-p)*fast[m] + p*full[m] for m in METHODS}
        assert min(mix[m] for m in CONTROLS) >= gain * mix["Automatic"]
    return low, high


def total(values, group, codes):
    return {m: sum(values[group, c][m] for c in codes) for m in METHODS}


def observed(values, codes):
    times = total(values, "Natural", codes)
    best = min(CONTROLS, key=times.get)
    return Fraction(times[best], times["Automatic"]), best, times["Automatic"], times[best]


def report():
    plan, builds = verify()
    jobs = {j["code"]: j for j in plan["jobs"] if j["panel"] == "Natural"}
    text = [
        "# How much does the mix of requests matter?",
        "",
        "These checks were designed **after** the [main comparison](RESULTS.md). They reuse its "
        "job medians and change no timed observation. Each input contains 4,096 rows. "
        "Each comparison chooses the fastest fixed control again across all six alternatives.",
        "",
        "The first two subsets divide the 99 natural requests by which engine Automatic chose. "
        "In the omission checks, remove one or two applications in every possible way. Report the "
        "lowest remaining ratio of best fixed time divided by automatic time. These checks ask "
        "whether one or two unusually expensive jobs account for the original advantage. "
        "They do not establish performance on another population.",
        "",
    ]
    for v in VERSIONS:
        values = {key: {m: twice(row[m]) for m in METHODS} for key, row in builds[v].items()}
        text.extend([
            "## CPython " + read(f"modules{v}.json")["python"], "",
            "| Natural requests | Count | Automatic ms | Best fixed | Fixed ms | Ratio |",
            "| --- | ---: | ---: | --- | ---: | ---: |",
        ])

        def line(label, codes):
            ratio, name, auto, base = observed(values, codes)
            text.append(f"| {label} | {len(codes)} | {auto/2e6:.5f} | {name} | "
                        f"{base/2e6:.5f} | {float(ratio):.4f}× |")

        line("All", CODES)
        for engine in ("Columns", "Getters"):
            line("Routed to " + engine, [c for c in CODES if jobs[c]["route"] == engine])
        sums = total(values, "Natural", CODES)
        for k in (1, 2):
            def omission(removed):
                remaining = {m: sums[m] - sum(values["Natural", c][m] for c in removed)
                             for m in METHODS}
                return Fraction(min(remaining[m] for m in CONTROLS), remaining["Automatic"])
            worst = min(combinations(CODES, k), key=omission)
            codes = [c for c in CODES if c not in worst]
            assert observed(values, codes)[0] == omission(worst)
            line("Without " + " and ".join(worst), codes)
        text += [
            "",
            "### A hypothetical mix of two fixed sizes",
            "",
            "Here each application is equally likely. Within each application a fraction of "
            "calls asks for all rows and the rest asks for exactly 16. This uses the separate "
            "First 16 and Full panels, whose input records differ. The model linearly combines "
            "the measured sums of job medians. It cannot predict a latency percentile or "
            "account for interactions between calls.",
            "",
            "| Fraction requesting all rows | Best fixed | Best fixed ÷ Automatic |",
            "| ---: | --- | ---: |",
        ]
        fast, full = (total(values, s, CODES) for s in ("First 16", "Full"))
        for percent in (0, 1, 5, 10, 25, 50, 75, 90, 95, 99, 100):
            mix = {m: (100-percent)*fast[m] + percent*full[m] for m in METHODS}
            best = min(CONTROLS, key=mix.get)
            text.append(f"| {percent}% | {best} | {mix[best]/mix['Automatic']:.4f}× |")
        text.append("")
        for goal in (Fraction(1), Fraction(11, 10)):
            bounds = room(fast, full, goal)
            if bounds:
                text.append(f"* Automatic reaches at least {float(goal):.2f}× against every fixed "
                            f"method when the full share is between approximately "
                            f"{float(100*bounds[0]):.2f}% and {float(100*bounds[1]):.2f}%.")
            else:
                text.append(f"* No mix reaches {float(goal):.2f}× against all fixed methods.")
        text.append("")
    text += [
        "## Arithmetic",
        "",
        "Let p denote the full share from zero to one. For each method with totals S for "
        "short requests and F for full requests, the modeled cost is (1 − p) S + p F. "
        "To reach a ratio r against every control, subtract r times the modeled Automatic "
        "cost from each control cost and require all six differences to be nonnegative. "
        "Intersect the six linear constraints with the unit interval. The [calculation](mix.py) "
        "uses exact rational arithmetic on the original half-nanosecond medians until display.",
    ]
    return "\n".join(text) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    content = report()
    if args.check:
        if args.check.read_bytes() != content.encode():
            raise SystemExit("Mix report mismatch")
        print("Verified all omission checks and modeled intervals")
    else:
        print(content, end="")
