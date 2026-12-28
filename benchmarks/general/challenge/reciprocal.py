"""Post-hoc comparison of the challenger with all three earlier methods."""
from fractions import Fraction
from math import prod
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import driver as d
import summary

VERSIONS = ("3.13", "3.15")
REFS = ("direct", "strong", "optimized")


def report_job(code, result, refs):
    ordinary, stress, times = [], [], []
    for key in d.keys(code):
        row = result["cases"][key]
        old = min(summary.twice(row, m) for m in refs)
        ratio = Fraction(old, summary.twice(row, "rival"))
        if key.split("/")[1] == "adverse":
            stress.append(ratio)
        else:
            ordinary.append(ratio)
            times.append(old)
    d.t.need((len(ordinary), len(stress)) == (6, 2), "missing cases")
    numerator = prod(ordinary)
    median4 = sum(sorted(times)[2:4])
    gates = (numerator >= 64, min(ordinary) > 1, min(stress) >= Fraction(1, 2),
             median4 >= 200000)
    return numerator, min(stress), sum(r > 1 for r in ordinary), median4, gates


def gm(number):
    return f"{float(number) ** (1 / 6):.4f}"


def render():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    d.bind()
    lock = d.locked()
    jobs = {}
    items = []
    for c in d.screen.LETTERS:
        for v in VERSIONS:
            path = HERE / c / ("py" + v.replace(".", "") + ".json")
            data = d.verify(d.t.read(path), lock)
            d.t.need(data["code"] == c and data["runtime"]["python"].startswith(v + "."),
                     "record under wrong filename")
            jobs[c, v] = data["result"]
            items.append(data)
    _, _, scores, issues = summary.group(d, lock, items)
    d.t.need(not issues and len(scores) == 99, "requires all 99 verified pairs")
    primary = {c: [report_job(c, jobs[c, v], REFS) for v in VERSIONS] for c in scores}
    basic = {c: [report_job(c, jobs[c, v], REFS[:2]) for v in VERSIONS] for c in scores}

    def passes(rows):
        return all(all(s[-1]) for s in rows)

    order = sorted(d.screen.LETTERS, key=lambda c: -min(s[0] for s in primary[c]))
    first = [c for c in order if passes(primary[c])]
    old = [c for c in order if passes(basic[c])]
    lead = [c for c in order if all(s[0] > 1 for s in primary[c])]
    print("# Which new competitors improve on the earlier methods?\n")
    print("This follow-up question was chosen **after** reading the [original comparison](RESULTS.md). "
          "It uses the identical 198 recordings and keeps all 99 targets. The new competitors "
          "could study the proposed methods and adapt them. An improvement here can reflect "
          "specialization or more efficient use of the same idea. It requires further testing "
          "on new applications.\n")
    print("All ratios divide the faster earlier median on each input by the new competitor’s median. "
          "Use Direct, Strong and Optimized as the earlier methods, except in the column marked D+S. "
          "Above one favors the new competitor. Each ordinary geometric mean uses six inputs. "
          "Rank by the smaller mean across both builds. The original four gates in the "
          "[plan](PLAN.md) apply on each build before rounding. An exact tie in rank follows "
          "assignment order.\n")
    print(f"* **{len(first)}/99** pass all gates against all three methods on both builds. "
          + (", ".join(first) if first else "No qualifying entries.") + "\n"
          f"* {len(lead)}/99 have ordinary geometric means above one on both builds.\n"
          f"* {len(old)}/99 pass all gates when compared only with Direct and Strong.\n")
    print("Wins count ordinary inputs out of 12 across both interpreters. Adverse is the "
          "smallest of four ratios. Time is the smaller ordinary reference median in µs. "
          "Missed lists every gate missed on at least one build. D+S is the smaller ordinary "
          "geometric mean against the first two controls.\n")
    print("| Competitor | 3.13 | 3.15 | Wins | Adverse | Time | D+S | Missed |")
    print("|---|---:|---:|---:|---:|---:|---:|---|")
    for code in order:
        a, b = primary[code]
        missed = [name for name, i, j in zip(
            ("2×", "wins", "adverse", "duration"), a[-1], b[-1]) if not (i and j)]
        print(f"| [{code}]({code}/review.md) | {gm(a[0])} | {gm(b[0])} | {a[2]+b[2]} | "
              f"{float(min(a[1], b[1])):.4f} | {min(a[3], b[3])/4000:.2f} | "
              f"{gm(min(x[0] for x in basic[code]))} | {', '.join(missed) or '—'} |")
    print("\nRegenerate this exploratory table with `python3 -B -S reciprocal.py` "
          "in a trusted checkout. See the [replay commands](README.md) for the underlying data.")


if __name__ == "__main__":
    render()
