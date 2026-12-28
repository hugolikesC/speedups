"""Verify the frozen interval tournament and print every selection and transfer result."""
from fractions import Fraction
from math import exp, fsum, log
from pathlib import Path
import argparse
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial
from trial import q, t

GROUPS = (*q.training.FAMILIES, "ledger", "affine")
BASES = (*trial.PANEL[:-1], "Best")


def records(base):
    manifest, checked = trial.inputs()
    pick = trial.locked(base, manifest, checked)
    development = trial.verify(t.read(HERE/"development-313.json"), base, manifest, checked,
                               required="development")
    paired = {}
    signature = None
    for version in trial.VERSIONS:
        file = "test-" + version.replace(".", "") + ".json"
        data = trial.verify(t.read(HERE / file), base, manifest, checked, required="test")
        env = data["runtime"]
        t.need(env["python"].startswith(version + "."), file + " runtime")
        fields = {key: row["info"] for key, row in data["cases"].items()}
        stamp = t.fingerprint([env["os"], env["machine"], data["sequence"], fields])
        t.need(signature in (None, stamp), "input or output mismatch across runtimes")
        signature = stamp
        paired[file] = data
    return checked, pick, development, paired


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|---|" + "---:|" * (len(head)-1))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def escape(text):
    return "".join(c if c.isalnum() or c in " .,-/" else f"&#{ord(c)};" for c in text)


def selection(checked, pick, development):
    order, scores = q.rank(development)
    rows = []
    for rank, m in enumerate(order, 1):
        values = [log(x) / 3 for x in scores[m].values()]
        rows.append([rank, m, *(f"{exp(v):.5f}" for v in values), f"{exp(min(values)):.5f}",
                     f"{exp(fsum(values)/3):.5f}"])
    print("# Transfer after selecting one interval engine\n")
    print(f"**{pick['selected']}** was locked on the [3.13 training record](development-313.json) "
          f"from {len(rows)}/{len(q.CODES)} eligible assignments. The [choice](choice.json) "
          "uses the largest minimum family geometric mean of Generic time divided by entrant "
          "time. Ties use the pooled mean and then assignment order. Ranking compares exact "
          "products before rounding. A training win can reflect selection noise.\n")
    print("## Training scores\n")
    table(["Rank", "Code", *q.training.FAMILIES, "Worst", "Pooled"], rows)
    omitted = [[code, checked["slots"][code]["status"], escape(checked["slots"][code]["reason"])]
               for code in q.CODES if code not in order]
    print("## Search exclusions\n")
    if omitted:
        table(["Code", "Status", "Reason or failing check"], omitted)
    else:
        print("All assignments qualified.\n")


def metrics(rows, name):
    ratios = [Fraction(r[name], r["Selected"]) for r in rows]
    wins = sum(x > 1 for x in ratios)
    losses = sum(x < 1 for x in ratios)
    total = sum(r[name] for r in rows) / sum(r["Selected"] for r in rows)
    geo = exp(fsum(map(log, ratios)) / len(rows))
    return [f"{total:.4f}", f"{geo:.4f}", wins, len(rows)-wins-losses, losses,
            f"{float(min(ratios)):.4f}", f"{float(max(ratios)):.4f}"]


def exact_ns(x):
    return f"{x//2:,}" + (".5" if x % 2 else "")


def transfer(paired):
    sums, comparisons, detail = [], [], []
    for file, rec in paired.items():
        version = rec["runtime"]["python"]
        for index, field in enumerate(("Full", "First")):
            rows = {}
            for key in rec["sequence"]:
                row = {m: q.twice(rec["cases"][key], m, index) for m in trial.PANEL}
                row["Best"] = min(row[m] for m in trial.PANEL[:-1])
                rows[key] = row
                losses = [m for m in trial.PANEL[:-1] if row[m] < row["Selected"]]
                detail.append([version, field, escape(key), *(exact_ns(row[m]) for m in trial.PANEL),
                               ", ".join(losses) or "—"])
            groups = {g: [v for k, v in rows.items() if k.startswith(g+"/")] for g in GROUPS}
            groups["Prior"] = sum((groups[g] for g in GROUPS[:3]), [])
            groups["New"] = groups["ledger"] + groups["affine"]
            groups["All"] = list(rows.values())
            for group, subset in groups.items():
                sums.append([f"[{version}]({file})", field, group, len(subset),
                             *(f"{sum(r[m] for r in subset)/2e6:.4f}" for m in (*trial.PANEL, "Best"))])
                for name in BASES:
                    comparisons.append([version, field, group, name, *metrics(subset, name)])
    print("## Transfer\n")
    print("The [plan](PLAN.md) fixes the code before transfer. Prior covers the 66 original "
          "streams. New covers twelve streams from two new applications. Seeds and profiles "
          "share designs. Generic is the original checked Interval. Selected can assume valid "
          "inputs. The comparison includes adapters, setup, every complete reply and engine "
          "release. First is the span through the first reply within Full. Neither is a "
          "process-start measurement.\n")
    print("Family uses each original study's chosen method or a predeclared specialist "
          "for a new domain. Best takes the lowest median of Direct, Basic, Family and Generic "
          "per stream. Ratios divide a baseline by Selected. Above one favors Selected. "
          "Geo weights streams equally. Sum divides total times. Counts and extrema use "
          "unrounded medians. The original applications were previously public and a high "
          "result on one group need not generalize.\n")
    print("### Ratios and strict comparisons\n")
    table(["CPython", "Cost", "Group", "Baseline", "Sum", "Geo", "Wins", "Ties", "Losses",
           "Min", "Max"], comparisons)
    print("### Sums of stream medians in milliseconds\n")
    table(["CPython", "Cost", "Group", "N", *trial.PANEL, "Best"], sums)
    print("### All transfer medians in nanoseconds\n")
    print("The last column lists every alternative strictly faster than Selected.\n")
    table(["CPython", "Cost", "Stream", *trial.PANEL, "Faster"], detail)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--held-directory", type=Path, default=HERE)
    checked, pick, dev, pair = records(parser.parse_args().held_directory)
    selection(checked, pick, dev)
    transfer(pair)
