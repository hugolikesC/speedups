"""Evaluate the already selected reverse-comparison winners on fresh applications."""
import argparse
from fractions import Fraction
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "outsiders"
sys.path.insert(0, str(DATA))
import tables as table

PICKS = ("BZ", "CK", "J", "AT", "CT", "AP")
REFERENCES = ("direct", "strong", "optimized", "special")
COLUMNS = ("2×", "wins", "adverse", "duration")


def result(name, jobs, seeds):
    pairs, stress, plain, duration = [], [], [], []
    identities, repeats, errors = {}, set(), []
    for v in table.VERSIONS:
        rows = jobs[v]["programs"][name]["jobs"]
        primary, baseline, times = [], [], []
        for kind in ("ordinary", "adverse"):
            seen = set()
            for seed in seeds:
                key = f"{name}/{kind}/{seed}"
                row = rows[key]
                cost = table.medians(row)
                if row.get("input") and row["input"] in seen:
                    repeats.add(kind)
                seen.add(row.get("input"))
                if (set(cost) != set(REFERENCES) | {"competitor"} or
                        not row.get("input") or not row.get("output")):
                    errors.append(f"{v} {kind} {seed}")
                    continue
                pair = row["input"], row["output"]
                if identities.setdefault(key, pair) != pair:
                    errors.append(f"mismatch {kind} {seed}")
                t = min(cost[method] for method in REFERENCES)
                r = Fraction(t, cost["competitor"])
                if kind == "adverse":
                    stress.append(r)
                else:
                    primary.append(r)
                    others = min(cost[m] for m in REFERENCES[:-1])
                    baseline.append(Fraction(others, cost["competitor"]))
                    times.append(t)
        if len(times) == 2:
            pairs.append((primary[0] * primary[1], min(primary)))
            plain.append(baseline[0] * baseline[1])
            duration.append(sum(times))
    repeated = ", ".join(sorted(repeats)) or "—"
    if errors:
        return False, ["—"] * 5 + [repeated, "Incomplete " + ", ".join(errors)]
    low = min(p[0] for p in pairs)
    flags = [low >= 4, min(p[1] for p in pairs) > 1, min(stress) >= Fraction(1, 2),
             min(duration) >= 200_000]
    failed = [column for column, flag in zip(COLUMNS, flags) if not flag]
    fields = [f"{float(a)**0.5:.4f}" for a, b in pairs]
    fields += [f"{float(min(plain))**0.5:.4f}", f"{float(min(stress)):.4f}",
               f"{min(duration)/4000:.2f}", repeated, ", ".join(failed) or "—"]
    return all(flags), fields


def render(runs, seeds):
    if len(set(seeds)) != 2:
        raise ValueError("expected two different seeds")
    outcomes = {code: result(code, runs, seeds) for code in table.t.LETTERS}
    print("# Six new challengers on independent applications\n")
    print("The [transfer rule](FOLLOWUP.md) selected the six using the earlier "
          "[reverse comparison](RECIPROCAL.md). It fixed the test before these "
          "[application timings](../outsiders/RESULTS.md). A pass needs complete "
          "evidence on both versions. An incomplete entry remains in the denominator.\n")
    print("Each ratio divides an earlier method’s median by the challenger’s median. "
          "Above one favors the challenger. Python columns give the ordinary geometric mean "
          "over both seeds against the fastest of Direct, Strong, Optimized and Special on "
          "each input. Without Special and Time use the weaker build, and Adverse is the "
          "smallest of four ratios. Time is the ordinary reference median in microseconds. "
          "Repeated identifies identical input payloads across seeds.\n")
    for label, codes in (("Six selected before transfer", PICKS),
                         ("Other entries for context", [k for k in outcomes if k not in PICKS])):
        print("## " + label + "\n")
        winners = [k for k in codes if outcomes[k][0]]
        print(f"**{len(winners)}/{len(codes)} passed**" +
              (". " + ", ".join(winners) if winners else "") + "\n")
        print("| Code | 3.13 | 3.15 | Without Special | Adverse | Time | Repeated | Missed |")
        print("|---|---:|---:|---:|---:|---:|---|---|")
        for code in codes:
            print("| " + " | ".join([f"[{code}]({code}/review.md)", *outcomes[code][1]]) + " |")
        print()
    print("Rebuild with `python3 -B -S reference_transfer.py` in a trusted source tree.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path)
    args = parser.parse_args()
    manifest = table.t.read(DATA / "sources.json")
    files = args.files or [DATA / f"py{v}.json" for v in (313, 315)]
    render(table.combine(manifest, files), table.t.unseal(manifest)["seeds"])


if __name__ == "__main__":
    main()
