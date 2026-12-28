"""Print both checked ranking records as Markdown after offline verification."""

import argparse
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from statistics import geometric_mean
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as r


def medians(row, field):
    """Integer nanoseconds doubled to retain exact half-nanosecond medians."""
    costs = {}
    for label in r.METHODS:
        sample = sorted(pair[field] for pair in row["ns"][label])
        costs[label] = sample[4] + sample[5]
    costs["Best"] = min(costs["Whole"], costs["Basic"])
    return costs


def summary(values, label):
    pairs = [(x[label], x["TopK"]) for x in values]
    ratios = [a / b for a, b in pairs]
    wins = sum(a > b for a, b in pairs)
    ties = sum(a == b for a, b in pairs)
    total = sum(a for a, _ in pairs)
    cost = sum(b for _, b in pairs)
    return (total / 2e6, total / cost, geometric_mean(ratios), min(ratios), max(ratios),
            wins, ties, len(pairs) - wins - ties)


def line(*values):
    print("| " + " | ".join(map(str, values)) + " |")


def header(*names):
    line(*names)
    line("---", *(["---:"] * (len(names) - 1)))


def section(block, field):
    label = "Complete streams" if field == 0 else "Construction through first answer"
    print(f"### {label}\n")
    costs = {key: medians(block["cases"][key], field) for key in block["sequence"]}
    header("Method", "Sum ms", "Sum ratio", "GM", "Min", "Max", "Wins", "Ties", "Losses")
    for method in (*r.METHODS, "Best"):
        stats = summary(costs.values(), method)
        line(method, f"{stats[0]:.6f}", *(f"{x:.5f}" for x in stats[1:5]), *stats[5:])
    print("\nPer-stream medians in microseconds. Ratios divide the named method by TopK.\n")
    header("Stream", *r.METHODS, "Best label", "Best ratio", "AP ratio", "Control ratio",
           "Faster than TopK")
    for key, values in costs.items():
        top = values["TopK"]
        faster = sorted((m for m in r.METHODS if values[m] < top), key=values.get)
        line(key, *(f"{values[m]/2000:.4f}" for m in r.METHODS),
             "Whole" if values["Whole"] <= values["Basic"] else "Basic",
             *(f"{values[m]/top:.5f}" for m in ("Best", "AP", "Control")),
             ", ".join(faster) or "–")
    print()


def render(lock, records):
    print("# Checked top k on the published ranking streams\n")
    print("These are known workloads. The checked API was designed with access to "
          "the original outcomes. This comparison measures changes in engineering "
          "and input validation on those streams.\n")
    print(f"Manifest SHA-256 {lock}. Each method has one excluded warmup and "
          "ten measured calls per stream. The complete duration includes setup, "
          "all replies and engine release. The first-answer duration includes "
          "setup and the first batch. Every method pays for validation.\n")
    for data in records:
        env = data["record"]["runtime"]
        print(f"- CPython {env['python']} on {env['os']} {env['machine']}, "
              f"record SHA-256 {data['sha256']}")
    print("\nWhole sorts all IDs. Basic selects with a heap. AP is the original "
          "fixed prototype. Control repeats Whole on development and runs the "
          "application specialist on test. Best picks the lower of Whole and "
          "Basic on each stream, showing Whole on a tie. It has hindsight.\n")
    print("Above one favors TopK. The sum ratio divides the sum of method medians "
          "by the TopK sum. GM weights stream ratios equally. Min and max are "
          "individual ratios. TopK wins and losses use strict, unrounded comparisons. "
          "The paired seeds share application code. Measurement noise can dominate "
          "short calls. These results cannot guarantee gains on new inputs.\n")
    for stage in r.PANELS:
        for data in records:
            body = data["record"]
            panel = body["panels"][stage]
            print(f"## {stage.title()} · CPython {body['runtime']['python']} · "
                  f"{len(panel['sequence'])} streams\n")
            for field in (0, 1):
                section(panel, field)


def checked():
    lock = r.check_lock()
    reference = r.collect("verify")
    records = []
    for version in r.VERSIONS:
        data = r.t.read(r.HERE / ("py" + version.replace(".", "") + ".json"))
        record = r.verify(data, lock, reference)
        r.t.need(record["runtime"]["python"].startswith(version + "."), "runtime filename")
        records.append(data)
    return lock, records


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, metavar="NEW.md")
    args = parser.parse_args()
    result = checked()
    with redirect_stdout(StringIO()) as output:
        render(*result)
    raw = output.getvalue().encode("utf-8")
    if args.out:
        with args.out.open("xb") as f:
            f.write(raw)
    else:
        sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
