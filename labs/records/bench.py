"""Local batch timing and retained-allocation comparisons using only the standard library."""

from __future__ import annotations

import argparse
from bisect import bisect_left
import gc
from hashlib import sha256
import json
import math
from platform import python_implementation, python_version
from random import Random
from statistics import median
from time import perf_counter_ns, process_time_ns
import tracemalloc

if __package__:
    from .batches import FactoredBatch, PrefixBatch
    from .order import ordered_lcp, prefix_plan
    from .prefixes import RecordPrefix, measure, plan
    from .workloads import generate_workloads
else:
    from batches import FactoredBatch, PrefixBatch
    from order import ordered_lcp, prefix_plan
    from prefixes import RecordPrefix, measure, plan
    from workloads import generate_workloads


def _require(ok, label):
    if not ok:
        raise AssertionError(label)


def _time(call, loops):
    start_cpu = process_time_ns()
    start = perf_counter_ns()
    for _ in range(loops):
        call()
    wall = perf_counter_ns() - start
    cpu = process_time_ns() - start_cpu
    return wall / loops, cpu / loops


def _timings(calls, repeat, *, equivalent=True):
    """Warm each method, then time batched calls in rotating order."""
    names = list(calls)
    if equivalent:
        reference = calls[names[0]]()
        for name in names[1:]:
            _require(calls[name]() == reference, ("baseline differs", name))
        del reference
    loops = {}
    samples = {key: [] for key in calls}
    for name, call in calls.items():
        _, cpu = _time(call, 1)
        loops[name] = max(1, min(1024, round(2_000_000 / max(1, cpu))))
    for i in range(repeat):
        shift = i % len(names)
        for name in names[shift:] + names[:shift]:
            samples[name].append(_time(calls[name], loops[name]))
    out = {}
    for name, values in samples.items():
        wall, cpu = zip(*values)
        center = median(wall)
        out[name] = {
            "median_ns": round(center),
            "mad_ns": round(median(abs(v - center) for v in wall)),
            "cpu_median_ns": round(median(cpu)),
            "loops_per_trial": loops[name],
        }
    if len(names) > 1:
        first = out[names[0]]["median_ns"]
        for stat in out.values():
            stat["speedup"] = round(first / max(1, stat["median_ns"]), 3)
    return out


def _allocations(call):
    """Hold the returned object for a separate single-call tracemalloc reading."""
    if tracemalloc.is_tracing():
        raise RuntimeError("run without an existing tracer or use --no-memory")
    gc.collect()
    tracemalloc.start(1)
    try:
        result = call()
        retained, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    del result
    return {"retained_bytes": retained, "peak_bytes": peak}


def _parts(rows, size, seed):
    rng = Random(seed)
    line = b"north-building/registry group=archives source=catalog version=17\n"
    head = (line * (size // len(line) + 1))[:size - 4] + b"END:"
    tails = []
    for i in range(rows):
        state = rng.choice(("ready", "active", "pending"))
        tails.append(f"id={rng.randrange(10**8):08d} state={state} event={i}\n".encode())
    return head, tails


def _interleave(head, tails):
    templates = [bytes([ch]) + head[1:] for ch in b"ABCD"]
    return [templates[i % 4] + t for i, t in enumerate(tails)]


def _flat(head, tails):
    return [head + t for t in tails]


def _bridge(head, tails, needle):
    """Simple exact baseline with access to the same shared representation."""
    pos = head.find(needle)
    if pos >= 0:
        return [pos] * len(tails)
    start = max(0, len(head) - len(needle) + 1)
    edge = head[start:]
    return [start + i if (i := (edge + tail).find(needle)) >= 0 else -1 for tail in tails]


def _document_cases(report, rows, size, seed, repeat, memory):
    cases, facts = report["timings"], report["facts"]
    head, tails = _parts(rows, size, seed)
    flat = _flat(head, tails)
    batch = PrefixBatch(head, tails)
    _require(list(batch) == flat, "known batch round trip")
    facts["known_documents"] = {
        "full_bytes": batch.total_units, "stored_payload_bytes": batch.stored_units,
    }
    cases["build_from_parts"] = _timings(
        {"flat": lambda: _flat(head, tails), "shared": lambda: PrefixBatch(head, tails)},
        repeat, equivalent=False,
    )

    def find_case(label, docs, shared, query):
        cases[label] = _timings({
            "flat_find": lambda: [s.find(query) for s in docs],
            "shared_bridge": lambda: _bridge(shared.prefix, shared.tails, query),
            "shared_find": lambda: shared.find(query),
        }, repeat)

    target = b"state=ready"
    find_case("find_tail", flat, batch, target)
    find_case("find_absent", flat, batch, b"unknown-field")
    find_case("find_crossing", flat, batch, b"END:id=")
    find_case("find_early", flat, batch, head[:4])
    if size >= 4096:
        # The last unit of the common head also occurs throughout the long
        # periodic query. Some tails match only after several more repeats.
        periodic = (b"ab" * ((size + 1) // 2))[-size:]
        repeats = [b"ab" * (i % 12) + (b"!" if i % 3 else b"?") for i in range(rows)]
        long_batch = PrefixBatch(periodic, repeats)
        query = periodic[-(min(8192, size) - 1):] + b"!"
        find_case("find_long_crossing", list(long_batch), long_batch, query)
        facts["long_pattern_bytes"] = len(query)
    tiny = PrefixBatch(b"log ", tails)
    find_case("find_short_control", list(tiny), tiny, b"state=ready")
    cases["sha256"] = _timings({
        "flat_hash": lambda: [sha256(s).digest() for s in flat],
        "shared_hash": batch.digests,
    }, repeat)

    # The baseline reuses both sorted keys and precomputed exclusive upper
    # bounds. Query suffixes end in decimal digits, so a simple increment works.
    ordered = tuple(sorted(flat))
    index = batch.index()
    suffixes = [s[:4 + i % 4] for i, s in enumerate(tails[:32])]
    queries = [head + s for s in suffixes]
    bounds = [(q, q[:-1] + bytes([q[-1] + 1])) for q in queries]
    facts["queries_per_index_call"] = len(queries)
    cases["build_index"] = _timings(
        {"sort_full": lambda: tuple(sorted(flat)), "index_tails": batch.index},
        repeat, equivalent=False,
    )
    cases["prefix_counts"] = _timings({
        "flat_bisect": lambda: [bisect_left(ordered, hi) - bisect_left(ordered, lo)
                                for lo, hi in bounds],
        "full_query": lambda: [index.count(q) for q in queries],
        "tail_only": lambda: [index.count_tail(s) for s in suffixes],
    }, repeat)

    mixed = _interleave(head, tails)
    found = FactoredBatch(mixed)
    _require(found.rows() == mixed, "automatic factor round trip")
    cases["factor_setup"] = _timings(
        {"discover": lambda: FactoredBatch(mixed)}, repeat, equivalent=False,
    )
    cases["mixed_find"] = _timings({
        "flat_find": lambda: [s.find(target) for s in mixed],
        "after_discovery": lambda: found.find(target),
        "discover_and_find": lambda: FactoredBatch(mixed).find(target),
    }, repeat)
    stats = cases["mixed_find"]
    saved = stats["flat_find"]["median_ns"] - stats["after_discovery"]["median_ns"]
    setup = cases["factor_setup"]["discover"]["median_ns"]
    shared = found.stored_units < found.total_units
    facts["mixed_documents"] = {
        "full_bytes": found.total_units, "stored_payload_bytes": found.stored_units,
        "groups": found.groups, "has_shared_payload": shared,
        "estimated_searches_to_amortize_setup": (
            math.ceil(setup / saved) if shared and saved > 0 else None
        ),
    }

    def sorted_plan():
        ids = sorted(range(rows), key=mixed.__getitem__)
        return ids, ordered_lcp(mixed, ids)

    ids, lengths = prefix_plan(mixed)
    _require(sorted(ids) == list(range(rows)), "grouping permutation")
    _require(lengths == ordered_lcp(mixed, ids), "grouping lengths")
    _require(sum(lengths) == sum(sorted_plan()[1]), "grouping objective")
    cases["order_and_lengths"] = _timings({
        "sorted_then_lcp": sorted_plan, "prefix_plan": lambda: prefix_plan(mixed),
    }, repeat, equivalent=False)

    if memory:
        def source():
            return _parts(rows, size, seed)

        alloc = report["allocations"]
        alloc["flat_documents"] = _allocations(lambda: _flat(*source()))
        alloc["known_batch"] = _allocations(lambda: PrefixBatch(*source()))
        alloc["mixed_flat"] = _allocations(lambda: _interleave(*source()))
        alloc["mixed_discovered"] = _allocations(lambda: FactoredBatch(_interleave(*source())))
        alloc["tail_index_additional"] = _allocations(batch.index)


def _record_cases(report, rows, size, seed, repeat, memory):
    cases, facts = report["timings"], report["facts"]
    encode = json.JSONEncoder(ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode
    # Approximately size bytes of fixed nested reference data.
    large = generate_workloads(2, seed=seed, scale=max(1, size // 312))[1]["prefix"]
    for label, fixed in (("large", large), ("tiny", [{"v": 1}])):
        suffixes = [[{"event": i, "status": "open" if i % 2 else "closed"}] for i in range(rows)]
        payloads = [{"records": fixed + suffix} for suffix in suffixes]
        compiled = RecordPrefix(fixed)
        # A deliberately strong handwritten specialization. It assumes exactly
        # one valid new record per row, a fixed schema and a nonempty head.
        staged = encode({"records": fixed}).encode()[:-2] + b","

        def full():
            return [encode(obj).encode() for obj in payloads]

        def manual():
            return [b"".join((staged, encode(s[0]).encode(), b"]}")) for s in suffixes]

        def cold():
            layout = RecordPrefix(fixed)
            return [layout.render(s) for s in suffixes]

        def snapshots():
            layout = RecordPrefix(fixed)
            return [layout.build(s) for s in suffixes]

        docs = snapshots()
        _require([doc.body() for doc in docs] == full(), "record bodies")
        facts[f"json_{label}"] = {
            "prefix_bytes": compiled.prefix_bytes, "total_bytes": sum(map(len, docs)),
        }
        cases[f"json_{label}"] = _timings({
            "full_encoder": full, "hand_staged": manual,
            "render": lambda: [compiled.render(s) for s in suffixes],
            "compile_and_render": cold,
        }, repeat)
        cases[f"json_{label}_setup"] = _timings({
            "compile": lambda: RecordPrefix(fixed),
        }, repeat, equivalent=False)
        if memory:
            alloc = report["allocations"]
            alloc[f"json_{label}_flat"] = _allocations(full)
            alloc[f"json_{label}_snapshots"] = _allocations(snapshots)

    fixtures = generate_workloads(rows, seed=seed)
    templates, docs = {}, []
    for item in fixtures:
        name = item["workload"]
        if name not in templates:
            templates[name] = RecordPrefix(item["prefix"])
        docs.append(templates[name].build(item["suffix"]))
    bodies = [doc.body() for doc in docs]
    native = lambda: sorted(range(rows), key=bodies.__getitem__)
    planned = plan(docs)
    before, after = measure(docs), measure(docs, planned)
    _require(after == measure(docs, native()), "ordering byte maximum")
    facts["json_order"] = {
        "adjacent_bytes_before": before.shared_bytes, "adjacent_bytes_after": after.shared_bytes,
        "adjacent_items_before": before.shared_items, "adjacent_items_after": after.shared_items,
        "total_bytes": after.total_bytes,
    }
    cases["json_order"] = _timings({
        "sort_ready_bytes": native, "plan_prepared": lambda: plan(docs),
    }, repeat, equivalent=False)


def run(*, rows=192, prefix_bytes=16384, repeat=5, seed=17, memory=True):
    if any(type(v) is not int for v in (rows, prefix_bytes, repeat, seed)):
        raise TypeError("rows, prefix_bytes, repeat and seed must be integers")
    if rows < 4 or prefix_bytes < 8 or repeat < 1:
        raise ValueError("require rows >= 4, prefix_bytes >= 8 and repeat >= 1")
    report = {
        "parameters": {"python": python_implementation() + " " + python_version(),
                       "rows": rows, "prefix_bytes": prefix_bytes, "seed": seed, "repeat": repeat},
        "facts": {}, "timings": {}, "allocations": {},
    }
    _document_cases(report, rows, prefix_bytes, seed, repeat, memory)
    _record_cases(report, rows, prefix_bytes, seed, repeat, memory)
    return report


def _display(report):
    print(json.dumps(report["parameters"], sort_keys=True))
    print(f"{'case':<22} {'method':<22} {'median us':>11} {'MAD us':>10} {'ratio':>10}")
    for case, methods in report["timings"].items():
        for name, s in methods.items():
            ratio = f"{s['speedup']:.2f}x" if "speedup" in s else ""
            print(f"{case:<22} {name:<22} {s['median_ns']/1000:>11.2f} "
                  f"{s['mad_ns']/1000:>10.2f} {ratio:>10}")
    if report["allocations"]:
        print(f"\n{'tracked allocation':<30} {'retained bytes':>16} {'peak bytes':>16}")
        for name, mem in report["allocations"].items():
            print(f"{name:<30} {mem['retained_bytes']:>16,d} {mem['peak_bytes']:>16,d}")
    print("\n" + json.dumps(report["facts"], indent=2, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int)
    parser.add_argument("--prefix-bytes", type=int)
    parser.add_argument("--repeat", type=int)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--no-memory", action="store_true")
    parser.add_argument("--quick", action="store_true", help="smaller defaults for a smoke test")
    parser.add_argument("--json", action="store_true", help="include CPU medians and loop counts")
    args = parser.parse_args()
    defaults = (48, 4096, 3) if args.quick else (192, 16384, 5)
    try:
        result = run(rows=defaults[0] if args.rows is None else args.rows,
                     prefix_bytes=defaults[1] if args.prefix_bytes is None else args.prefix_bytes,
                     repeat=defaults[2] if args.repeat is None else args.repeat,
                     seed=args.seed, memory=not args.no_memory)
    except ValueError as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        _display(result)


if __name__ == "__main__":
    main()
