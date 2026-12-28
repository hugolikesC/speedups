"""Combine both complete outsider matrices and print the verified Markdown report."""

import argparse
from contextlib import redirect_stdout
from html import escape
from io import StringIO
from pathlib import Path
from statistics import geometric_mean
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t
from evaluate import KINDS, METHODS, need

VERSIONS = ("3.13", "3.15")
CONTROLS = ("Fastest", "All four", "Special", "Base", "Rival")
OTHERS = ("direct", "strong", "competitor", "special")


def combine(manifest, paths):
    lock = t.inventory(manifest)
    runs = {}
    for path in paths:
        data = t.read(path)
        record = t.verify(data, manifest, lock=lock)
        runtime = record["runtime"]
        version = runtime["python"].rsplit(".", 1)[0]
        split = record["batch"].split("/")[-1]
        run = runs.setdefault(version, dict(runtime=runtime, split=split, hashes={}, programs={}))
        need(runtime == run["runtime"] and split == run["split"], "mixed runtime or partition")
        need(not run["programs"].keys() & record["programs"].keys(), "duplicate targets")
        run["programs"].update(record["programs"])
        run["hashes"][record["batch"]] = data["sha256"]
    need(set(runs) == set(VERSIONS) and
         all(set(run["programs"]) == set(t.LETTERS) for run in runs.values()),
         "need exactly 99 slots on both CPython 3.13 and 3.15")
    return runs


def median2(values):
    middle = sorted(values[1:])  # The first element is the excluded warmup.
    return middle[4] + middle[5]


def medians(row):
    if "error" in row:
        return {}
    return {m: median2(row["ns"][m]) for m in METHODS if row["status"][m] == "ok"}


def comparators(cost):
    if "direct" not in cost:
        return {}
    available = [m for m in OTHERS if m in cost]
    best = min(available, key=cost.get)
    result = {"Fastest": best}
    if len(available) == 4:
        result["All four"] = best
    if "special" in cost:
        result["Special"] = "special"
    if "strong" in cost:
        result["Base"] = min(("direct", "strong"), key=cost.get)
    if "competitor" in cost:
        result["Rival"] = "competitor"
    return result


def stats(rows, label):
    pairs, counts = [], {}
    for key, row in rows:
        cost = medians(row)
        opponent = comparators(cost).get(label)
        if opponent and "optimized" in cost:
            a, b = cost[opponent], cost["optimized"]
            pairs.append((a, b))
            counts.setdefault(key.split("/")[0], []).append(a > b)
    if not pairs:
        return (0, *["–"] * 9)
    ratios = [a / b for a, b in pairs]
    wins = sum(a > b for a, b in pairs)
    ties = sum(a == b for a, b in pairs)
    both = [all(pair) for pair in counts.values() if len(pair) == 2]
    return (len(pairs), f"{sum(a for a, _ in pairs)/2e6:.4f}",
            f"{sum(b for _, b in pairs)/2e6:.4f}",
            f"{geometric_mean(ratios):.5f}", f"{min(ratios):.5f}", f"{max(ratios):.5f}",
            wins, ties, len(pairs) - wins - ties, f"{sum(both)}/{len(both)}")


def line(*values):
    print("| " + " | ".join(map(str, values)) + " |")


def header(*values):
    line(*values)
    line("---", *(["---:"] * (len(values) - 1)))


def cell(label):
    text = escape(label)
    for ch in ("\\", "|", "*", "_", "[", "]", "~", "`"):
        text = text.replace(ch, "\\" + ch)
    return text


def rows_for(programs, seeds, kind):
    for code in t.LETTERS:
        for seed in seeds:
            key = f"{code}/{kind}/{seed}"
            yield key, programs[code]["jobs"][key]


def compare(runs, kind, seeds):
    print(f"## {kind.title()} traffic\n")
    print("Each runtime has 198 planned jobs. N counts comparable jobs for that row. "
          "Totals sum job medians in milliseconds over exactly those jobs.\n")
    header("Python", "Control", "N", "Control ms", "Opt ms", "GM", "Min", "Max",
           "Wins", "Ties", "Losses", "Both")
    for v in VERSIONS:
        rows = list(rows_for(runs[v]["programs"], seeds, kind))
        for label in CONTROLS:
            line(v, label, *stats(rows, label))
    for v in VERSIONS:
        print(f"\n### {v} · {kind} · microseconds per job\n")
        header("Job", "Direct", "Strong", "Opt", "Rival", "Special", "Fastest label",
               "Fastest/Opt", "Special/Opt", "Base/Opt", "Faster methods")
        for key, row in rows_for(runs[v]["programs"], seeds, kind):
            cost = medians(row)
            controls = comparators(cost)
            values = [f"{cost[m]/2000:.4f}" if m in cost else "–" for m in METHODS]
            ratios, losses = ["–"]*3, "–"
            if controls and "optimized" in cost:
                b = cost["optimized"]
                ratios = [f"{cost[controls[k]]/b:.5f}" if k in controls else "–"
                          for k in ("Fastest", "Special", "Base")]
                losses = ", ".join(m for m in OTHERS if m in cost and cost[m] < b) or "none"
            line(key, *values, controls.get("Fastest", "–"), *ratios, losses)
    print()


def inventory(runs):
    print("## Programs and issues\n")
    print("The first two columns of descriptions use the 3.13 generator. "
          "Status entries include absent sources, label errors, repeated seed inputs, "
          "incorrect replies and exceptions. A suffix @0 means warmup, @1 to @10 a "
          "scored pass. A mismatch includes the digest of the observed literal.\n")
    header("Code", "Ordinary", "Adverse")
    issues = []
    for code in t.LETTERS:
        a, b = (runs[v]["programs"][code] for v in VERSIONS)
        labels = a["labels"] or ["–", "–"]
        line(code, *(cell(s) for s in labels))
        if a["labels"] != b["labels"]:
            issues.append(("both", code, "different labels"))
        for key, row in a["jobs"].items():
            other = b["jobs"][key]
            for field in ("input", "output"):
                if row.get(field) != other.get(field):
                    issues.append(("both", key, "different or missing " + field))
        for v, program in zip(VERSIONS, (a, b), strict=True):
            for flag in t.findings(program):
                issues.append((v, code, flag))
    print("\n### Every exception, warning and exclusion\n")
    if issues:
        header("Runtime", "Target or job", "Detail")
        for v, code, why in issues:
            line(v, code, cell(why))
    else:
        print("No issues recorded.")


def render(manifest, runs):
    seeds = t.unseal(manifest)["seeds"]
    print("# Independent applications for 99 fixed programs\n")
    print(f"Manifest SHA-256 {manifest['sha256']}. Seeds {seeds[0]} and {seeds[1]}. "
          "Each method starts from fresh inputs, builds any indexes, returns a complete "
          "answer and releases its working state. One warmup is excluded from the ten "
          "scored calls. No implementation was chosen using these results.\n")
    for v in VERSIONS:
        env = runs[v]["runtime"]
        print(f"- CPython {env['python']} on {env['os']} {env['machine']}, "
              f"{len(runs[v]['hashes'])} batch records")
    print("\nOrdinary traffic is primary. Each ratio divides a control median by the "
          "optimized median. Above one favors optimized. Fastest is the best correct "
          "alternative available on each job. All four restricts it to jobs with all "
          "four alternatives. Special is the application specialist. Base takes the "
          "faster of Direct and Strong and requires both. Rival is the independent "
          "challenger. Fastest and Base have hindsight. A tied label uses Direct, "
          "Strong, Rival, Special order.\n")
    print("GM gives each eligible job equal weight. Both counts targets with two wins "
          "among targets with two eligible jobs. Wins and losses are strict and use "
          "unrounded times. Dashes mark unavailable measurements or ratios. A failed "
          "reference blocks ratios for that job. See the inventory for every issue. "
          "These synthetic workloads do not establish general odds of improvement.\n")
    for kind in KINDS:
        compare(runs, kind, seeds)
    inventory(runs)
    print("\n### Record SHA-256\n")
    for v in VERSIONS:
        for batch, pin in sorted(runs[v]["hashes"].items(), key=lambda x: int(x[0].split("/")[0])):
            print(f"- {v} batch {batch} · {pin}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("files", type=Path, nargs="*")
    parser.add_argument("--manifest", type=Path, default=t.HERE / "sources.json")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    files = args.files or [t.HERE / name for name in ("py313.json", "py315.json")]
    manifest = t.read(args.manifest)
    runs = combine(manifest, files)
    with redirect_stdout(StringIO()) as out:
        render(manifest, runs)
    raw = out.getvalue().encode("utf-8")
    need(len(raw) <= t.LIMIT, "report too large")
    if args.out:
        with args.out.open("xb") as f:
            f.write(raw)
    else:
        sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
