"""Report complete-history costs separately from ranking with supplied edits."""

import argparse
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t


def costs(row, field):
    result = {}
    for method, pairs in row["ns"].items():
        values = sorted(pair[field] for pair in pairs)
        result[method] = values[2] + values[3]
    return result


def line(*fields):
    print("| " + " | ".join(map(str, fields)) + " |")


def header(*fields):
    line(*fields)
    line("---", *(["---:"] * (len(fields) - 1)))


def comparison(jobs, labels, field):
    unit, divisor = ("ms", 2e6) if field == 0 else ("µs", 2000)
    print(f"\n{'Complete sequence' if field == 0 else 'Through first reply'} in {unit}.\n")
    header("Job", "Direct", "Builtin", "Package", "Direct ratio", "Builtin ratio",
           "Best ratio", "Faster controls")
    for job in labels:
        values = costs(jobs[job], field)
        a, b, c = (values[m] for m in t.h.MAIN)
        faster = [m for m in ("Direct", "Builtin") if values[m] < c]
        line(job, *(f"{v/divisor:.5f}" for v in (a, b, c)),
             *(f"{v/c:.5f}" for v in (a, b, min(a, b))), ", ".join(faster) or "none")


def render(records):
    first = records[0]["record"]
    info = first["history"]
    print("# One public source history, two package APIs\n")
    print(f"{info['revisions']} successive versions of tools/verify.py, "
          f"{info['full_bytes']:,} input bytes, growing from {info['first']:,} "
          f"to {info['last']:,} bytes. The [plan](PLAN.md) defines the fixed vocabulary, "
          "physical rows, score updates and reducer boundary law.\n")
    print("The six scored passes after warmup each start fresh. Compare medians. "
          "Ratios divide a control by the package. Above one favors the package. "
          "Best takes the faster control on each job with hindsight. The faster-control "
          "column uses strict comparisons before rounding. Short calls are noisy. "
          "These views of one file do not give independent evidence across projects.\n")
    print("## Work observed outside the clock\n")
    header("Reducer", "Scan calls", "Merge calls", "Bytes given to scan", "Share of full bytes")
    for job in ("linefeeds", "keywords"):
        d = first["jobs"][job]["detail"]
        line(job, d["scans"], d["merges"], d["submitted_bytes"],
             f"{d['submitted_bytes']/info['full_bytes']:.2%}")
    print("\nThese counts exclude discovery comparisons and tree maintenance. "
          "Both costs are included in the package timing.\n")
    header("Ranking", "Slots", "k", "Replacements", "Max batch", "Empty batches",
           "At least ¼ touched", "Different replies")
    for kind in ("vocabulary", "rows"):
        d = first["jobs"][kind + "/supplied"]["detail"]
        line(kind, *(d[k] for k in ("slots", "k", "edits", "peak", "empty", "dense", "different")))
    print("\nFor linefeeds, Direct counts LF bytes and Builtin splits on LF. For "
          "keywords, Direct tallies regular-expression matches with Counter and "
          "Builtin counts each keyword in the match list. For rankings, Direct "
          "uses stable sorting and Builtin uses heapq.nlargest. Both controls "
          "trust the valid ranking inputs. TopK includes its checks.\n")
    for data in records:
        record = data["record"]
        jobs = record["jobs"]
        env = record["runtime"]
        print(f"## CPython {env['python']} · {env['os']} {env['machine']}\n")
        print(f"Record SHA-256 {data['sha256']}.\n")
        print("### Complete snapshots")
        for field in (0, 1):
            comparison(jobs, ("linefeeds", "keywords", "vocabulary/complete", "rows/complete"), field)
        print("\n### Supplied score changes\n")
        print("The client already provides the initial scores and subsequent changes. "
              "This comparison omits score discovery.")
        for field in (0, 1):
            comparison(jobs, ("vocabulary/supplied", "rows/supplied"), field)
        print("\n### Score discovery alone\n")
        print("Scores emits every full score vector. Changes emits the first vector "
              "and later changed pairs. Both start from complete bytes. The outputs "
              "differ. These times should not be added to or subtracted from the "
              "integrated medians.\n")
        header("Ranking", "Scores ms", "Changes ms", "Scores first µs", "Changes first µs")
        for kind in ("vocabulary", "rows"):
            row = jobs[kind + "/discovery"]
            line(kind, *(f"{costs(row, field)[m]/divisor:.5f}"
                         for field, divisor in ((0, 2e6), (1, 2000)) for m in t.h.DISCOVERY))
        print()
    print("Frozen manifest SHA-256 " + first["manifest"] + ".")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    lock, reference = t.lock(), t.collect("verify")
    records = []
    for version in ("3.13", "3.15"):
        data = t.read(t.HERE / ("py" + version.replace(".", "") + ".json"))
        body = t.verify(data, lock, reference)
        t.need(body["runtime"]["python"].startswith(version + "."), "runtime filename")
        records.append(data)
    with redirect_stdout(StringIO()) as out:
        render(records)
    raw = out.getvalue().encode("utf-8")
    if args.out:
        with args.out.open("xb") as f:
            f.write(raw)
    else:
        sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
