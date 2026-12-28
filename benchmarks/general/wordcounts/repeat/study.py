"""Six-way comparison over complete versions of one public source file."""
import argparse
from collections import Counter
from fractions import Fraction
import gc
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import trial as t

N = 8
PRODUCT = "WordRanking"
METHODS = (*t.METHODS, PRODUCT)
LOCK = HERE / "sources.json"
SUBJECT = t.ROOT / "speedups" / "words.py"


def schedule(index):
    t.need(type(index) is int and 1 <= index <= N, "process index")
    rng = Random(283657 + index)
    result = [list(METHODS)]
    for _ in range(2):
        names = sorted(METHODS, key=lambda _: rng.getrandbits(64))
        rows = [[names[(i + k) % 6] for k in (0, 1, 5, 2, 4, 3)] for i in range(6)]
        result.extend(sorted(rows, key=lambda _: rng.getrandbits(64)))
    positions, edges = Counter(), Counter()
    for order in result[1:]:
        t.need(sorted(order) == sorted(METHODS), "method permutation")
        positions.update(enumerate(order))
        edges.update(zip(order, order[1:]))
    t.need(len(positions) == 36 and set(positions.values()) == {2}, "position imbalance")
    t.need(len(edges) == 30 and set(edges.values()) == {2}, "edge imbalance")
    return result


def pins():
    return dict(schema="rank-processes-1", base=t.lock(), files={
        "speedups/words.py": sha256(SUBJECT.read_bytes()).hexdigest(),
        **{k: sha256((HERE / k).read_bytes()).hexdigest()
           for k in ("study.py", "test_study.py", "PLAN.md")}})


def root():
    fixed = t.read(LOCK)
    t.need(fixed == pins(), "source identity mismatch")
    return t.digest(fixed)


def checked():
    from speedups import words
    t.need(Path(words.__file__).resolve() == SUBJECT, "unexpected package")
    return words.WordRanking


def from_first(cls, docs):
    engine = cls.from_first(docs[0], t.h.K)
    for raw in docs:
        yield engine.apply(raw)


def exercise(product, docs, expected, orders, clock=perf_counter_ns):
    result = {name: [] for name in METHODS}
    for order in orders:
        for name in order:
            gc.collect(0)
            begin = clock()
            stream = from_first(product, docs) if name == PRODUCT else t.run(name, docs)
            kept = [next(stream)]
            first = clock()
            kept.extend(stream)
            del stream
            end = clock()
            result[name].append([end - begin, first - begin])
            t.exact(kept, expected)
            del kept
    return result


def validate(row, lock, info, index, version):
    t.need(set(row) == {"manifest", "inputs", "runtime", "index", "schedule", "ns"}
           and row["manifest"] == lock and row["inputs"] == t.digest(info)
           and type(row["index"]) is int and row["index"] == index
           and row["schedule"] == schedule(index), "process header")
    env = t.runtime(row["runtime"])
    t.need(env["python"].startswith(version + "."), "build/file mismatch")
    t.need(set(row["ns"]) == set(METHODS), "process methods")
    for samples in row["ns"].values():
        t.need(type(samples) is list and len(samples) == 13 and all(
            type(p) is list and len(p) == 2 and type(p[0]) is int and type(p[1]) is int
            and 0 < p[1] <= p[0] for p in samples), "invalid samples")
    return row


def costs(row, which):
    times = {m: median([Fraction(pair[which]) for pair in samples[1:]])
             for m, samples in row["ns"].items()}
    best = min(t.METHODS[:-1], key=times.get)
    product = times[PRODUCT]
    return best, times[best], times["Incremental"], product


def comparison(prefix, rows, which):
    print("### " + ("First answer" if which else "Whole history") + "\n")
    print("| Process | Fastest full | Full ms | Prototype ms | Package ms | Full / package | Prototype / package |")
    print("|---|---|---:|---:|---:|---:|---:|")
    ratios = [[], []]
    for index, row in enumerate(rows, 1):
        best, full, prototype, product = costs(row, which)
        ratios[0].append(full / product)
        ratios[1].append(prototype / product)
        fields = [f"[{index}]({prefix}-{index}.json)", best]
        fields.extend(f"{float(x)/1e6:.6f}" for x in (full, prototype, product))
        fields.extend(f"{float(x[-1]):.4f}" for x in ratios)
        print("| " + " | ".join(fields) + " |")
    print()
    for title, values in zip(("Fastest full count", "Earlier prototype"), ratios):
        wins = sum(v > 1 for v in values)
        ties = sum(v == 1 for v in values)
        print(f"* {title} had a median ratio of {float(median(values)):.4f}×, "
              f"range {float(min(values)):.4f}–{float(max(values)):.4f}×. "
              f"The package won {wins} of {len(values)}, with {ties} ties.")
    print()
    return min(ratios[0]) >= 2


def report(pin, info):
    print("# Word ranking across fresh processes\n")
    print("Each process repeats the same [public history](../README.md). Each line uses "
          "12 measured calls per method after warmup. The [plan](PLAN.md) fixes the order, "
          "costs and success criterion. Full is the fastest median among four complete "
          "counts selected per process and period. Prototype is the earlier incremental "
          "method. Package is WordRanking. Ratios above one favor the package.\n")
    passed, ids, machines = [], set(), set()
    for tag, v in (("313", "3.13"), ("315", "3.15")):
        rows = []
        for i in range(1, N + 1):
            one = validate(t.read(HERE / f"py{tag}-{i}.json"), pin, info, i, v)
            ns = t.digest(one["ns"])
            t.need(ns not in ids, "repeated clock vector")
            ids.add(ns)
            rows.append(one)
        env = rows[0]["runtime"]
        t.need(all(r["runtime"] == env for r in rows), "mixed builds")
        machines.add((env["machine"], env["os"]))
        print(f"## CPython {env['python']} on {env['os']} {env['machine']}\n")
        passed.append(comparison("py" + tag, rows, 0))
        comparison("py" + tag, rows, 1)
    t.need(len(machines) == 1, "platform mismatch")
    print("The package " + ("passed" if all(passed) else "missed") +
          " the 2× whole-history criterion across all 16 processes. "
          "These processes share one input, one host and a fixed hash seed.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    for name in ("freeze", "check", "report", "replay"):
        mode.add_argument("--" + name, action="store_true")
    mode.add_argument("--measure", type=int, choices=range(1, N + 1))
    args = ap.parse_args()
    if not __debug__:
        ap.error("assertions required")
    info, docs, expected = t.reference()
    if args.freeze:
        t.save(LOCK, pins())
        print(root())
        return
    pin = root()
    if args.report:
        report(pin, info)
        return
    product = checked()
    if args.measure is not None:
        idx = args.measure
        env = t.runtime(t.environment())
        version = env["python"].rsplit(".", 1)[0]
        path = HERE / ("py" + version.replace(".", "") + f"-{idx}.json")
        t.need(not path.exists(), "choose an unrecorded process")
        orders = schedule(idx)
        row = dict(manifest=pin, inputs=t.digest(info), runtime=env, index=idx,
                   schedule=orders, ns=exercise(product, docs, expected, orders))
        t.need(t.reference()[0] == info, "input drift")
        t.save(path, validate(row, root(), info, idx, version))
        print(path.name, t.digest(row))
        return
    exercise(product, docs, expected, [METHODS], clock=lambda: 0)
    if args.replay:
        report(pin, info)
    else:
        print("All complete answers agree", t.digest(info))


if __name__ == "__main__":
    main()
