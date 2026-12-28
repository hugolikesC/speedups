"""Verify py313.json and py315.json and emit the complete comparison as Markdown."""
import argparse
from fractions import Fraction
from math import exp, fsum, log
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native
import protocol as p
import trial

ALTERNATIVES = tuple(m for m in p.METHODS if m != "Converge")
BASES = (*ALTERNATIVES, "Native", "Best")


def paired(c, base, frozen, eligibility):
    records = {}
    same = None
    for suffix in ("313", "315"):
        path = HERE / f"py{suffix}.json"
        data = p.read(path)
        trial.verify(data, c, base, frozen, eligibility)
        env = data["runtime"]
        p.need(env["python"].startswith("3." + suffix[1:] + "."), "version mismatch")
        pairs = {k: [v["info"], v["work"]] for k, v in data["cases"].items()}
        signature = p.fingerprint([env["os"], env["machine"], pairs])
        p.need(same is None or same == signature, "host, input, output or work mismatch")
        same = signature
        records[path.name] = data
    return records


def median2(rows):
    times = {}
    for m in p.METHODS:
        ns = sorted(rows[m])
        times[m] = ns[2] + ns[3]
    times["Native"] = min(times["Direct"], times["Reset"])
    times["Best"] = min(times[m] for m in ALTERNATIVES)
    return times


def metrics(cases, baseline):
    if not cases:
        return ["—"] * 8
    ratios = {k: Fraction(v[baseline], v["Converge"]) for k, v in cases.items()}
    wins, losses = sum(r > 1 for r in ratios.values()), sum(r < 1 for r in ratios.values())
    total = sum(v[baseline] for v in cases.values()) / sum(v["Converge"] for v in cases.values())
    geo = exp(fsum(map(log, ratios.values())) / len(ratios))
    worst = min(sorted(ratios), key=ratios.get)
    return [f"{total:.4f}", f"{geo:.4f}", wins, len(ratios) - wins - losses, losses,
            f"{float(ratios[worst]):.4f}", f"{float(max(ratios.values())):.4f}", worst]


def result(base, mine):
    if base == mine:
        return "Tie"
    return ("W " if base > mine else "L ") + f"{base/mine:.4f}×"


def label(s):
    return "".join(c if c.isalnum() or c in " .,-" else f"&#{ord(c)};" for c in s)


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|---|" + "---:|" * (len(head)-1))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def render(records):
    first = next(iter(records.values()))
    roster = first["study"]["register"]
    assigned = sum(item["status"] == "eligible" for item in roster.values())
    env = first["runtime"]
    keys = [f"{code}/{seed}" for code in p.CODES if roster[code]["status"] == "eligible"
            for seed in p.SEEDS]
    print("# Does a suffix determine the final state?\n")
    print(f"The [fixed comparison](PLAN.md) includes **{assigned}/{len(roster)}** assignments "
          f"and {len(keys)} streams per runtime on {env['os']} {env['machine']}. Every call "
          "returns all final states. The two seeds share an application design. These are "
          "synthetic transfer cases, with application-specific Python controls.\n")
    print("Provided starts with validated immutable inputs. Checked pays for full validation "
          "and release inside every call, including the Python methods. Each median uses six "
          "balanced passes and excludes one warmup. The links give the raw nanoseconds.\n")
    print("Native takes the faster median of the C forward loop and the C last-reset loop "
          "on each stream. Best also considers the Python forward loop, bytes translation and "
          "the author's Hand control. A ratio divides the baseline time by Converge time. "
          "Above one favors Converge. Compare against Native to separate algorithmic savings "
          "from a change of language. Best is an oracle across these five controls.\n")

    sums, comparisons, split, all_rows = [], [], [], []
    for file, data in records.items():
        version = data["runtime"]["python"]
        for mode in p.MODES:
            cases = {k: median2(data["cases"][k][mode]["ns"]) for k in keys}
            sums.append([f"[{version}]({file})", mode, *(f"{sum(r[m] for r in cases.values())/2e6:.4f}"
                        for m in (*p.METHODS, "Native", "Best"))])
            for b in BASES:
                comparisons.append([version, mode, b, *metrics(cases, b)])
            for reset in (True, False):
                group = {k: v for k, v in cases.items() if bool(data["cases"][k]["info"]["resets"]) == reset}
                split.append([version, mode, "yes" if reset else "no", len(group), *metrics(group, "Best")])
            for key, row in cases.items():
                all_rows.append([version, mode, key, *(f"{row[m]//2000}.{5*(row[m]%2000):04d}"
                                  for m in p.METHODS), *(result(row[m], row["Converge"])
                                  for m in ("Native", "Hand", "Best"))])
    print("## Sum of median times in milliseconds\n")
    table(["CPython", "Inputs", *p.METHODS, "Native", "Best"], sums)
    print("## All paired ratios\n")
    print("Sum divides total times. Geo weights each stream equally. Wins, ties, losses and "
          "the worst stream use exact median comparisons before rounding.\n")
    columns = ["Sum", "Geo", "Wins", "Ties", "Losses", "Min", "Max", "Worst"]
    table(["CPython", "Inputs", "Baseline", *columns], comparisons)
    print("## Best baseline by availability of a constant transition\n")
    print("The split depends on the table alone. A reset code may never occur in a history.\n")
    table(["CPython", "Inputs", "Reset row", "Streams", *columns], split)

    print("## Assignment register\n")
    table(["Code", "Status", "Application or reason"], [
        [code, roster[code]["status"], label(roster[code].get("label", roster[code]["reason"]))]
        for code in p.CODES])
    print("## Every median in microseconds\n")
    print("W and L name a strict Converge win or loss against the indicated control.\n")
    table(["CPython", "Inputs", "Stream", *p.METHODS, "vs Native", "vs Hand", "vs Best"], all_rows)
    print("## Untimed native work\n")
    print("Both runtimes agree. S and A count states and event codes. H counts histories. "
          "Reset fwd and Conv fwd count ordinary forward transitions. Span counts event positions "
          "in Converge's reverse reset searches. Steps counts suffix positions in two-endpoint "
          "probes. Cells counts individual entries composed in full maps. Reset, mono and map "
          "hits count histories solved by each route. A pause uses the reset-aware fallback. "
          "No certificate on a history means this search could not prove convergence within "
          "its budget or made no attempt. The counters describe different operations and "
          "omit setup, validation and output allocation.\n")
    work = []
    for key in keys:
        case = first["cases"][key]
        info, counters = case["info"], case["work"]
        c = counters["Converge"]
        work.append([key, *(info[k] for k in ("states", "alphabet", "histories", "events")),
                     counters["Reset"]["forward"], c["forward"], c["reset_span"], c["steps"],
                     info["states"] * c["layers"], c["reset_hits"], c["mono_hits"],
                     c["map_hits"], c["pauses"]])
    table(["Stream", "S", "A", "H", "Events", "Reset fwd", "Conv fwd", "Span", "Steps",
           "Cells", "Reset hits", "Mono hits", "Map hits", "Pauses"], work)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--held-directory", type=Path, default=HERE)
    args = parser.parse_args()
    with native.compiled() as module:
        render(paired(module, args.held_directory, *trial.enrollments()))
