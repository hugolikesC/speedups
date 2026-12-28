"""Read and check snapshot recordings, then print the paired timing report."""
from collections import Counter
from pathlib import Path
from statistics import geometric_mean, median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark as q


def records():
    all_data = {}
    prior = None
    for version in ("313", "315"):
        file = "py" + version + ".json"
        data = q.verify(q.t.read(q.HERE / file))
        label = data["runtime"]["python"]
        q.t.need("".join(label.split(".")[:2]) == version, file + " version")
        identity = q.t.wire({k: {f: v for f, v in row.items() if f != "ns"}
                             for k, row in data["cases"].items()})
        q.t.need(prior is None or identity == prior, "inputs and work differ by runtime")
        prior = identity
        all_data[f"[{label}]({file})"] = data["cases"]
    return all_data


def mid(row, name, field=0):
    return median(pair[field] for pair in row["ns"][name])


def stats(items, name, field):
    a = [mid(x, name, field) for x in items]
    b = [mid(x, q.METHODS[-1], field) for x in items]
    ratios = [l / r for l, r in zip(a, b)]
    wins = sum(l > r for l, r in zip(a, b))
    ties = sum(l == r for l, r in zip(a, b))
    return (f"{sum(a)/1e6:.4f}", f"{sum(b)/1e6:.4f}", f"{sum(a)/sum(b):.4f}",
            f"{geometric_mean(ratios):.4f}", wins, ties, len(ratios) - wins - ties,
            f"{min(ratios):.4f}", f"{max(ratios):.4f}")


def line(*items):
    print("|", " | ".join(map(str, items)), "|")


def table(*items):
    line(*items)
    line("---", *(["---:"] * (len(items) - 1)))


def render(both):
    method = q.METHODS[-1]
    print("# SnapshotReducer on complete byte snapshots\n")
    print("Whole scans each snapshot. Positional reuses 4,096-byte blocks at the "
          "same offset. V is the original chosen editor. Package means SnapshotReducer. "
          "Development and test reuse previously examined inputs. The four fresh "
          "programs were written independently for the [plan](PLAN.md). Each program "
          "has two seeds. These streams are synthetic.\n")
    print("The clock covers construction, detection, all answers and release with "
          "replies still available. First ends when the initial answer is ready. "
          "Each input contributes its median of eight balanced measurements after "
          "a warmup. Ratios divide baseline by package so above one favors the package. "
          "Sum divides summed medians. GM weights streams equally. Wins, ties and "
          "losses use the unrounded medians from the package perspective.\n")
    for field, cost in enumerate(("Complete jobs", "Through the first answer")):
        print(f"## {cost}\n")
        table("Group", "CPython", "Baseline", "Base ms", "Package ms", "Sum", "GM",
              "Wins", "Ties", "Losses", "Min", "Max")
        for group in q.GROUPS:
            for runtime, cases in both.items():
                jobs = [c for k, c in cases.items() if k.startswith(group + "/")]
                for name in q.METHODS[:-1]:
                    line(group, runtime, name, *stats(jobs, name, field))
        print()
    print("## Direct work and callback counts\n")
    print("Inputs and counts match on both runtimes. Discovery and matching can "
          "inspect additional bytes outside these callbacks. The per-revision "
          "bounds were checked independently for each package invocation.\n")
    table("Group", "Method", "Snapshots", "Scan bytes", "Scan calls", "Merge calls",
          "No scan", "Peak scans", "Peak merges")
    for group in q.GROUPS:
        jobs = [c for k, c in next(iter(both.values())).items() if k.startswith(group + "/")]
        for name in q.METHODS:
            work = [row["work"][name] for row in jobs]
            totals = Counter()
            for row in work:
                totals.update(row["total"])
            line(group, name, sum(row["documents"] for row in jobs),
                 totals["scanned_bytes"], totals["scan_calls"], totals["merge_calls"],
                 sum(row["no_scan"] for row in work),
                 max(row["peak"][1] for row in work), max(row["peak"][2] for row in work))
    print()
    for runtime, cases in both.items():
        print(f"## Every stream on CPython {runtime}\n")
        table("Program and seed", "Package ms", "Whole / package", "Positional / package",
              "V / package", "First package ms", "Faster controls")
        for group in q.GROUPS:
            for key, row in sorted(cases.items()):
                if not key.startswith(group + "/"):
                    continue
                package = mid(row, method)
                ratios = [f"{mid(row, n)/package:.4f}" for n in q.METHODS[:-1]]
                faster = [n for n in q.METHODS[:-1] if mid(row, n) < package]
                line(key, f"{package/1e6:.5f}", *ratios,
                     f"{mid(row, method, 1)/1e6:.5f}", ", ".join(faster) or "—")
        print()
    print("A method can lose when the whole operation is cheap, most content "
          "changes, or finding and maintaining reusable pieces costs too much. "
          "Measurements on a single host do not establish general timing bounds.")


if __name__ == "__main__":
    render(records())
