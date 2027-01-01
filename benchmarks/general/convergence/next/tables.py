"""Render the sealed development decision alone, or the two-build confirmation."""
import argparse
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import geometric_mean
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study as p
import trial as t

BUILDS = ("3.13", "3.15")
GROUPS = {k: (k,) for k in (*p.BASE, "Special")}
GROUPS.update(Prior=p.BASE[:3], Native=p.BASE, Best=(*p.BASE, "Special"))


def escape(label):
    return "".join(c if c.isalnum() or c in " .,-" else f"&#{ord(c)};" for c in label)


def grid(titles, rows):
    yield "| " + " | ".join(titles) + " |"
    yield "| " + " | ".join(["---"]*len(titles)) + " |"
    for row in rows:
        p.need(len(row) == len(titles), "report width")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def compare(row, group="Best", target="Locked"):
    fastest = min(GROUPS[group], key=row.get)
    return Fraction(row[fastest], row[target]), fastest


def stats(items, group, target="Locked"):
    if not items:
        return (0, *["—"]*7)
    ratios = []
    left = right = 0
    for row in items:
        ratio, method = compare(row, group, target)
        ratios.append(ratio)
        left += row[method]
        right += row[target]
    wins = sum(r > 1 for r in ratios)
    ties = sum(r == 1 for r in ratios)
    return (len(items), f"{left/2e6:.3f}", f"{right/2e6:.3f}", f"{left/right:.3f}",
            f"{geometric_mean(ratios):.3f}", f"{float(min(ratios)):.3f}",
            f"{float(max(ratios)):.3f}", f"{wins}/{ties}/{len(items)-wins-ties}")


def machine(env):
    return "CPython " + env["python"] + " · Darwin arm64 · " + escape(env["compiler"]["version"])


def development(lock, data, choice):
    selected = choice["chosen"]
    costs = list(t.medians(data).values())
    ranking = choice["ranked"]
    yield "# Finite-event kernel selection"
    yield ""
    yield (f"**[{selected}](kernels/{selected}/kernel.c)** leads {len(ranking)} eligible submissions "
           f"over {len(costs)} development jobs at seed {p.DEVELOP[0]}. "
           f"Each method ran once for warmup and {len(data['study']['methods'])} times for scoring. "
           "The number of scored passes equals the number of active methods.")
    yield ""
    yield ("Rank minimizes the exact product of doubled medians, with ties in assignment order. "
           "The four controls do not enter selection. Native takes the fastest of those controls "
           "on each job. A Native-to-method ratio above one favors the method. Times sum matched "
           "medians. GM weights jobs equally. W/T/L gives strict wins, ties and losses for the method.")
    yield ""
    rows = []
    for i, code in enumerate(ranking):
        rows.append((i+1, f"[{code}](kernels/{code}/kernel.c)", *stats(costs, "Native", code)))
    for name in p.BASE:
        rows.append(("control", name, *stats(costs, "Native", name)))
    yield from grid(("Rank", "Method", "N", "Native ms", "Method ms", "Sum ×", "GM ×",
                     "Min ×", "Max ×", "W/T/L"), rows)
    yield "## Unscored kernel positions"
    yield ""
    excluded = [(code, slot["status"], escape(slot["reason"])) for code in p.CANDIDATES
                if (slot := lock["kernels"][code])["status"] != "candidate"]
    if excluded:
        yield from grid(("Code", "Status", "Reason"), excluded)
    else:
        yield "All submitted positions were scored."
        yield ""
    yield machine(data["runtime"])
    yield ""
    yield ("[Source freeze](sources.json) · [Preflight](development-check.json) · "
           "[Raw readings](development.json) · [Selection](selection.json) · [Protocol](PLAN.md)")
    yield ""
    yield f"SHA-256 of the selection record `{p.mark(choice)}`"
    yield ""
    yield ("These jobs were used to choose the kernel. Confirmation requires fresh applications "
           "and a locked winner. Earlier applications and their published timings have no weight "
           "in the confirmation comparison.")


def classify(rows, code):
    values, products, winners = [], [], []
    for tag in BUILDS:
        a, b = (compare(rows[tag][f"{code}/{seed}"]) for seed in p.TEST)
        products.append(a[0]*b[0])
        values.extend((a[0], b[0]))
        winners.extend((a[1], b[1]))
    wins = min(values) > 1
    return wins and min(products) >= 4, wins, values, winners


def confirmation(choice, eligible, records):
    winner = choice["chosen"]
    rows = {tag: t.medians(record) for tag, record in records.items()}
    slots = eligible["slots"]
    active = [c for c in p.APPS if slots[c]["status"] == "eligible"]
    outcomes = {code: classify(rows, code) for code in active}
    strict = sum(x[1] for x in outcomes.values())
    large = sum(x[0] for x in outcomes.values())
    yield "# Confirmation on new finite-event applications"
    yield ""
    yield (f"**[{winner}](kernels/{winner}/kernel.c)** was fixed by [development](DEVELOPMENT.md). "
           f"**{len(active)} of {len(p.APPS)}** new application positions were eligible. "
           f"In **{strict}** the locked method beat every control on both seeds and builds. "
           f"**{large}** also reached a two-seed geometric mean of at least 2× on each build.")
    yield ""
    yield ("Each job returns the complete tuple of final states for one independent history batch. "
           "Every call includes validation. The clock excludes compilation, imports, data generation "
           "and checking. One warmup precedes twelve balanced scored rounds.")
    yield ""
    yield ("Ratios divide control by Locked. Above one favors Locked. Prior takes the lowest median "
           "of Direct, Reset and Converge. Native includes Plain4 as well. Best also includes the "
           "Python application specialist. Each group uses hindsight separately per job. "
           "Times sum matched medians, Sum × divides those sums and GM weights each job equally. "
           "W/T/L counts strict wins, ties and losses for Locked.")
    yield ""
    yield from grid(("Build", "Control", "N", "Control ms", "Locked ms", "Sum ×", "GM ×",
                     "Min ×", "Max ×", "W/T/L"),
                    ((tag, name, *stats(list(rows[tag].values()), name))
                     for tag in BUILDS for name in GROUPS))
    yield "## How often can the initial state matter?"
    yield ""
    yield ("The independent oracle computed the final map for all possible starts in every history. "
           "Constant counts histories with the same answer for every start. A reset row is a "
           "single event mapping every state to the same successor. A history can coalesce even "
           "with no reset row. This split uses table structure and compares against Best.")
    yield ""
    splits = []
    for tag in BUILDS:
        for has in (False, True):
            keys = [key for key in rows[tag] if bool(records[tag]["jobs"][key]["info"]["resets"]) == has]
            info = [records[tag]["jobs"][key]["info"] for key in keys]
            split = [rows[tag][key] for key in keys]
            splits.append((tag, "yes" if has else "no", sum(w["constant"] for w in info),
                           sum(w["histories"] for w in info), *stats(split, "Best")))
    yield from grid(("Build", "Reset", "Constant", "Histories", "N", "Best ms", "Locked ms",
                     "Sum ×", "GM ×", "Min ×", "Max ×", "W/T/L"), splits)
    yield "## Fastest controls and downside"
    yield ""
    yield ("Each row counts fastest controls, resolving ties in header order. The final columns "
           "show the job with the smallest Best-to-Locked ratio and its control.")
    yield ""
    control_rows = []
    for tag in BUILDS:
        if rows[tag]:
            pairs = {key: compare(row) for key, row in rows[tag].items()}
            counts = Counter(name for ratio, name in pairs.values())
            worst = min(pairs, key=lambda k: pairs[k][0])
            control_rows.append((tag, *(counts[name] for name in GROUPS["Best"]), worst, pairs[worst][1]))
    yield from grid(("Build", *GROUPS["Best"], "Worst job", "Control"), control_rows)
    yield "## Assigned applications"
    yield ""
    yield (f"Columns a and b use seeds {p.TEST[0]} and {p.TEST[1]}. Each cell is Best / Locked. "
           "A strict result requires all four ratios above 1. A large result additionally "
           "requires the product on each build to reach 4. Decisions precede rounding.")
    yield ""
    per_code = []
    for code in p.APPS:
        entry = slots[code]
        if code not in outcomes:
            per_code.append((code, escape(entry["reason"]), entry["status"], *["—"]*4))
            continue
        big, wins, values, _ = outcomes[code]
        per_code.append((f"[{code}](applications/{code}/)", escape(entry["label"]),
                         "large" if big else ("strict" if wins else "mixed or loss"),
                         *(f"{float(x):.5f}" for x in values)))
    yield from grid(("Code", "Application or issue", "Result", "3.13 a", "3.13 b", "3.15 a", "3.15 b"),
                    per_code)
    for tag in BUILDS:
        yield machine(records[tag]["runtime"])
        yield ""
    yield ("[Plan](PLAN.md) · [Selection](selection.json) · [Eligible cases](eligibility.json) · "
           "[3.13](py313.json) · [3.15](py315.json)")
    yield ""
    yield ("These synthetic tasks share a finite-state model. Two seeds and two builds on one "
           "machine are paired replications. The comparison cannot isolate a language effect "
           "for Special or establish performance on arbitrary software.")


def render(dev=False, base=None):
    lock = p.frozen()
    _, data, choice = t.development(lock)
    if dev:
        lines = development(lock, data, choice)
    else:
        p.need(p.wire(lock) == p.wire(p.frozen(base or p.HERE/"applications")), "source drift")
        eligible = t.load_transfer(lock, choice)
        records = {}
        for tag, filename in zip(BUILDS, ("py313.json", "py315.json")):
            record = p.read(p.HERE/filename)
            p.need(t.validate(record, lock, eligible, choice) == tag, "wrong build filename")
            records[tag] = record
        lines = confirmation(choice, eligible, records)
    return ("\n".join(lines) + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--development", action="store_true")
    parser.add_argument("--held-directory", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    data = render(args.development, args.held_directory)
    if args.check:
        p.need(data == args.check.read_bytes(), "report differs")
        print("Report matches")
    else:
        sys.stdout.buffer.write(data)


if __name__ == "__main__":
    main()
