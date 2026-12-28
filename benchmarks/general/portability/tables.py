"""Render the two verified portability records as Markdown."""

import argparse
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from statistics import geometric_mean
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t


def line(*values):
    print("| " + " | ".join(map(str, values)) + " |")


def header(*names):
    line(*names)
    line("---", *(["---:"] * (len(names) - 1)))


def costs(row):
    # The doubled median is exact, including ties between direct and simple.
    result = {}
    for name, values in row["ns"].items():
        ordered = sorted(values)
        result[name] = ordered[3] + ordered[4]
    result["Best"] = min(result["Direct"], result["Simple"])
    return result


def summarize(rows, control):
    times = [costs(row) for row in rows]
    pairs = [(item[control], item["General"]) for item in times]
    ratios = [a / b for a, b in pairs]
    wins = sum(a > b for a, b in pairs)
    ties = sum(a == b for a, b in pairs)
    both = sum(all(a > b for a, b in pairs[i:i+2]) for i in range(0, len(pairs), 2))
    return (sum(a for a, _ in pairs) / 2e6, sum(b for _, b in pairs) / 2e6,
            geometric_mean(ratios), min(ratios), max(ratios), wins, ties, len(pairs)-wins-ties, both)


def group(records, codes, family, kind):
    generic, simple = ("Reuse", "whole row") if family == "READ" else ("TwoTouch", "eager")
    print(f"## {family} · {kind}\n")
    keys = [f"{code}/{kind}/{seed}" for code in codes if t.FAMILY[code] == family for seed in t.SEEDS]
    if not keys:
        print("No enrolled applications for this interface.\n")
        return
    print(f"{generic} on {len(keys)//2} applications, two jobs per application. "
          f"Simple uses the {simple} cache. Sums are milliseconds.\n")
    header("CPython", "Control", "Control ms", "General ms", "GM", "Min", "Max",
           "Wins", "Ties", "Losses", "Won both")
    for record in records:
        rows = [record["cases"][k] for k in keys]
        for control in ("Best", "Special"):
            stats = summarize(rows, control)
            line(record["runtime"]["python"], control, *(f"{x:.5f}" for x in stats[:5]), *stats[5:])
    print("\n### Calls to the supplied function\n")
    print("The counts cover Direct, Simple and General. An application specialist can "
          "avoid this function entirely. Counts are independent of clock readings.\n")
    header("Method", "Calls", "Share of Direct")
    total = sum(r["direct_calls"] for r in rows)
    for name in ("direct", "simple", "general"):
        calls = sum(r[name + "_calls"] for r in rows)
        line(name.title(), f"{calls:,}", f"{calls/total:.2%}")
    if family == "READ":
        print(f"\nGeneral bypassed {sum(r['bypass'] for r in rows):,} rows and observed "
              f"{sum(r['wide'] for r in rows):,} over-capacity read traces.")
    for record in records:
        print(f"\n### {record['runtime']['python']} job medians in microseconds\n")
        header("Job", "Rows", "Width", "Requests", *t.METHODS, "Best label",
               "Best ratio", "Special ratio", "General calls", "Losses")
        for key in keys:
            row = record["cases"][key]
            data = costs(row)
            g = data["General"]
            best = "Direct" if data["Direct"] <= data["Simple"] else "Simple"
            losses = [k for k in ("Best", "Special") if data[k] < g]
            line(key, row["rows"], row["width"], row["requests"],
                 *(f"{data[m]/2000:.4f}" for m in t.METHODS), best,
                 f"{data['Best']/g:.5f}", f"{data['Special']/g:.5f}",
                 row["general_calls"], ", ".join(losses) or "-")
    print()


def render(manifest, files):
    entries = t.unseal(manifest)["entries"]
    codes = [k for k in t.LETTERS if entries[k]["status"] == "included"]
    records = [t.unseal(f) for f in files]
    print("# Independent applications of two fixed optimizers\n")
    print(f"Enrollment SHA-256 {manifest['sha256']}. Included {len(codes)} of 99 applications. "
          "No implementation was selected using these measurements.\n")
    for data, record in zip(files, records, strict=True):
        env = record["runtime"]
        print(f"- CPython {env['python']} on {env['os']} {env['machine']}, "
              f"record SHA-256 {data['sha256']}")
    print("\n### Enrollment by interface\n")
    header("Interface", "Included", "Missing", "Rejected")
    for family in ("READ", "FIND"):
        line(family, *(sum(v["status"] == s and v["interface"] == family for v in entries.values())
                       for s in ("included", "missing", "rejected")))
    if len(codes) != len(t.LETTERS):
        print("\n### All exclusions\n")
        header("Code", "Interface", "Status", "Reason")
        for code in t.LETTERS:
            item = entries[code]
            if item["status"] != "included":
                line(code, item["interface"], item["status"], item["reason"] or "absent at freeze")
    print("\n### Reading the comparisons\n")
    print("Each job has one excluded warmup and eight measured calls per method. "
          "All disposable state is built and released within the call. The complete "
          "returned tuple remains alive at the stop. Best takes the faster median "
          "of Direct and Simple separately for each job, showing Direct on an exact tie. "
          "It has hindsight. Special is the application's own implementation.\n")
    print("A ratio divides the control by General. Above one favors General. GM gives "
          "every job equal weight. Min and max are individual ratios. Wins, ties and losses "
          "use unrounded medians. Won both counts applications where General beat that "
          "control on each seed. Each job row names any faster comparator. "
          "The two seeds share code. Results describe these inputs and runtimes only.\n")
    for family in ("READ", "FIND"):
        for kind in t.KINDS:
            group(records, codes, family, kind)


def checked(manifest):
    files, evidence = [], []
    for version in ("3.13", "3.15"):
        path = t.HERE / ("py" + version.replace(".", "") + ".json")
        data = t.read(path)
        record = t.verify(data, manifest)
        t.need(record["runtime"]["python"].startswith(version + "."), "runtime filename")
        files.append(data)
        evidence.append({key: {k: v for k, v in row.items() if k not in ("order", "ns", "warmup_ns")}
                         for key, row in record["cases"].items()})
    t.need(t.wire(evidence[0]) == t.wire(evidence[1]), "cross-version inputs, outputs or calls")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--manifest", type=Path, default=t.HERE / "sources.json")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    manifest = t.read(args.manifest)
    with redirect_stdout(StringIO()) as output:
        render(manifest, checked(manifest))
    text = output.getvalue()
    t.need(len(text.encode("utf-8")) <= t.LIMIT, "report too large")
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
