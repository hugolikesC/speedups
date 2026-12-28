"""Print verified paired splice comparisons, or write them to a new Markdown file."""

import argparse
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from statistics import geometric_mean, median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paired as p

BASES = ("Whole", "Blocks", "Control")
TITLES = {"test": "22 synthetic streams", "project": "Two file histories"}


def line(*cells):
    print("| " + " | ".join(map(str, cells)) + " |")


def header(*names):
    line(*names)
    line("---", *(["---:"] * (len(names) - 1)))


def twice(row, name, field):
    # For four passes, take the two middle order statistics. Skip the warmup.
    values = sorted(pair[field] for pair in row["ns"][name])
    return values[1] + values[2]


def costs(record, stage, field):
    return {key: {m: [twice(w["cases"][stage + "/" + key], m, field)
                      for w in record["workers"]] for m in p.METHODS}
            for key in sorted(record["protocol"]["groups"][stage])}


def aggregates(items, control):
    gm, sums = [], []
    for i in range(p.N):
        pairs = [(row[control][i], row["H"][i]) for row in items.values()]
        gm.append(geometric_mean(c / h for c, h in pairs))
        sums.append(sum(c for c, _ in pairs) / sum(h for _, h in pairs))
    return gm, sums


def spread(nums):
    return f"{median(nums):.4f} [{min(nums):.4f}, {max(nums):.4f}]"


def score(row, control):
    pairs = list(zip(row[control], row["H"], strict=True))
    wins = sum(c > h for c, h in pairs)
    ties = sum(c == h for c, h in pairs)
    losses = [str(i) for i, (c, h) in enumerate(pairs, 1) if c < h]
    return [c / h for c, h in pairs], wins, ties, losses


def section(stage, field, records):
    label = "Complete streams" if not field else "Setup through the first reply"
    print(f"## {TITLES[stage]} · {label}\n")
    by_version = [(r["runtime"]["python"], costs(r, stage, field)) for r in records]
    header("Python", "Control", "Worker GM", "Ratio of worker sums", "Wins", "Ties",
           "Losses", "Streams won 6/6", "Streams lost 6/6")
    for version, items in by_version:
        for control in BASES:
            gm, sums = aggregates(items, control)
            outcomes = [score(row, control) for row in items.values()]
            line(version, control, spread(gm), spread(sums),
                 sum(x[1] for x in outcomes), sum(x[2] for x in outcomes),
                 sum(len(x[3]) for x in outcomes), sum(x[1] == p.N for x in outcomes),
                 sum(len(x[3]) == p.N for x in outcomes))

    print("\n### Sums of stream medians per worker in ms\n")
    header("Python", "Worker", *p.METHODS)
    for version, items in by_version:
        for i in range(p.N):
            line(version, i + 1, *(f"{sum(r[m][i] for r in items.values())/2e6:.6f}"
                                   for m in p.METHODS))
    for version, items in by_version:
        print(f"\n### Paired stream ratios on {version}\n")
        header("Stream", "Control", *range(1, p.N + 1), "Median [min, max]", "Wins", "Ties",
               "Loss workers")
        for key, row in items.items():
            for control in BASES:
                ratios, wins, ties, losses = score(row, control)
                line(key, control, *(f"{x:.4f}" for x in ratios), spread(ratios),
                     wins, ties, ", ".join(losses) or "-")
    print()


def render(records):
    print("# Four splice editors in fresh processes\n")
    print("This [replication](PLAN.md) reuses the original 22 synthetic streams and "
          "two file histories. It tests variation across processes and orderings "
          "on these inputs. It supplies no new application holdout. "
          "[H](../H/README.md) stays fixed by the [original choice](../choice.json).\n")
    for record in records:
        env = record["runtime"]
        tag = env["python"].rsplit(".", 1)[0].replace(".", "")
        print(f"- [CPython {env['python']}](py{tag}.json) on {env['os']} {env['machine']}")
    print("\nEach worker sees all four methods on each stream. Workers 1 and 2, 3 and 4, "
          "and 5 and 6 use reversed stream orders within each pair. The four measured "
          "passes after warmup contribute one median per method, worker and stream. "
          "Complete times include creation, initial and subsequent replies and editor release. "
          "The second clock covers construction through the initial reply.\n")
    print("Each ratio divides the named control's time by H's time. Above one favors H. "
          "Whole rescans, Blocks maintains pieces, and Control is an application specialist. "
          "Within each worker GM weights streams equally. The ratio of sums instead divides "
          "the two sums of stream medians. Brackets give the lowest and highest worker ratios "
          "around the median of six. Counts classify strict wins for H, exact ties and losses "
          "before rounding. The final column of every stream table lists all losing worker "
          "numbers for H. A dash means none.\n")
    for stage in p.STAGES:
        for field in (0, 1):
            section(stage, field, records)


def checked():
    records = []
    for version in ("3.13", "3.15"):
        path = p.HERE / ("py" + version.replace(".", "") + ".json")
        record = p.verify(p.t.read(path))
        p.t.need(record["runtime"]["python"].startswith(version + "."), "wrong file version")
        records.append(record)
    p.same(records[0]["protocol"], records[1]["protocol"], "different input or work")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, metavar="NEW.md")
    args = parser.parse_args()
    with redirect_stdout(StringIO()) as buffer:
        render(checked())
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as f:
            f.write(buffer.getvalue())
    else:
        sys.stdout.write(buffer.getvalue())


if __name__ == "__main__":
    main()
