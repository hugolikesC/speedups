"""Compare exact log and byte deltas on synthetic version histories.

Run with --json for machine-readable measurements. All timing is local.
"""

from __future__ import annotations

import argparse
import json
from hashlib import sha256
from random import Random
from statistics import median
from struct import Struct
import sys
from time import perf_counter_ns
import zlib

if __package__:
    from . import byte_delta as binary, version_log as log
    from . import log_controls as ctl, bench_paged
    from .workload import Config, edits, generate
else:
    import byte_delta as binary
    import version_log as log
    import log_controls as ctl
    import bench_paged
    from workload import Config, edits, generate


def timed(fn, rounds, loops=1):
    """Median elapsed milliseconds per batch after one warm-up."""
    fn()
    samples = []
    for _ in range(rounds):
        start = perf_counter_ns()
        for _ in range(loops):
            fn()
        samples.append((perf_counter_ns() - start) / (1e6 * loops))
    return round(median(samples), 5)


def encoded(entry):
    return (json.dumps(entry, ensure_ascii=False, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf-8")


def require(ok):
    if not ok:
        raise AssertionError("A benchmark decoder disagreed with the reference")


def log_case(seed, versions, start_bytes, linear, rounds):
    """Version transitions in chronological order from one initial checkpoint."""
    start = next(edits(Config(seed, 0, start_bytes)))
    root = log.load(start)
    raw_root = tuple(start.splitlines(keepends=True))
    trace = list(generate(Config(seed, versions, 1024, append_only=linear,
                                 snapshots=False)))
    # For the flat baseline, even previously serialized event bytes are reusable.
    def flat_build():
        rows = []
        for v in trace:
            parent = v["parent"]
            before = rows[parent] if parent >= 0 else raw_root
            rows.append(before + tuple(map(encoded, v["append"])))
        return rows

    def persistent_build():
        tips = []
        for v in trace:
            parent = v["parent"]
            base = tips[parent] if parent >= 0 else root
            tips.append(base.extend(v["append"]))
        return tips

    rows = flat_build()
    tips = persistent_build()
    full = [b"".join(row) for row in rows]
    old = [root] + tips[:-1]
    parents = [root if t["parent"] < 0 else tips[t["parent"]] for t in trace]
    patches = [log.diff(a, b) for a, b in zip(old, tips)]
    parent_patches = [log.diff(a, b) for a, b in zip(parents, tips)]
    zipped = [zlib.compress(data, 1) for data in full]
    # The receiver has its own cursor objects. A branch switch must work
    # even if its exact destination has never been seen on this receiver.
    replica = log.load(start)
    archive = log.Archive(log.load(start))
    prior = [raw_root] + rows[:-1]
    flat = [ctl.flat_patch(a, b) for a, b in zip(prior, rows)]
    flat_receiver = ctl.FlatLog(start)
    for i in range(len(trace)):
        replica = log.restore(replica, patches[i])
        received = archive.apply(parent_patches[i])
        flat_receiver.apply(flat[i])
        require(replica.dump() == tips[i].dump() == received.dump()
                == full[i] == zlib.decompress(zipped[i]) == flat_receiver.dump())

    def restore_flat(data, append=False):
        target = ctl.FlatLog(start)
        apply = target.append if append else target.apply
        for frame in data:
            apply(frame)
        return target.byte_size

    def restore_latest(dump):
        cursor = root
        size = 0
        for patch in patches:
            cursor = log.restore(cursor, patch)
            size += len(cursor.dump()) if dump else cursor.byte_size
        return size

    def restore_parents(dump):
        receiver = log.Archive(root)
        size = 0
        for patch in parent_patches:
            cursor = receiver.apply(patch)
            size += len(cursor.dump()) if dump else cursor.byte_size
        return size

    def entry(name, data, write, read=None):
        return dict(method=name, bytes=sum(map(len, data)),
                    encode_ms=timed(write, rounds),
                    restore_ms=timed(read, rounds) if read else None)

    cases = [
        entry("join encoded rows", full, lambda: sum(len(b"".join(x)) for x in rows)),
        entry("zlib 1", zipped, lambda: sum(len(zlib.compress(x, 1)) for x in full),
              lambda: sum(len(zlib.decompress(x)) for x in zipped)),
        entry("flat / previous", flat,
              lambda: sum(len(ctl.flat_patch(a, b)) for a, b in zip(prior, rows)),
              lambda: restore_flat(flat)),
        entry("log / previous", patches,
              lambda: sum(len(log.diff(a, b)) for a, b in zip(old, tips)),
              lambda: restore_latest(False)),
        entry("log / parent", parent_patches,
              lambda: sum(len(log.diff(a, b)) for a, b in zip(parents, tips)),
              lambda: restore_parents(False)),
    ]
    # An ordered stream can also compress delta frames. Keep the checks
    # in the measured path. This trades away independent frame decoding.
    packed = list(ctl.sync_pack(patches))
    require(list(ctl.sync_unpack(packed)) == patches)

    def compressed_log():
        frames = [log.diff(a, b) for a, b in zip(old, tips)]
        return sum(map(len, ctl.sync_pack(frames)))

    def restored_log():
        cursor = root
        for frame in ctl.sync_unpack(packed):
            cursor = log.restore(cursor, frame)
        return cursor.byte_size

    cases.append(entry("stream + log", packed, compressed_log, restored_log))
    # The clean append controls assume a known base, ordering and framing.
    if linear:
        fresh = [row[len(prev):] for row, prev in zip(rows, prior)]
        streams = [b"".join(chunk) for chunk in fresh]
        require(start + b"".join(streams) == full[-1])
        frames = list(ctl.sync_pack(streams))
        require(list(ctl.sync_unpack(frames)) == streams)
        cases.append(entry("known new rows", streams,
                           lambda: sum(len(b"".join(x)) for x in fresh),
                           lambda: restore_flat(streams, True)))
        cases.append(entry("stream + new rows", frames,
                           lambda: sum(map(len, ctl.sync_pack(streams))),
                           lambda: restore_flat(ctl.sync_unpack(frames), True)))
    phases = dict(load_initial_log_ms=timed(lambda: log.load(start), rounds),
                  flat_initial_buffer_ms=timed(lambda: ctl.FlatLog(start), rounds),
                  flat_build_ms=timed(flat_build, rounds),
                  log_build_ms=timed(persistent_build, rounds),
                  previous_restore_and_dump_ms=timed(lambda: restore_latest(True), rounds),
                  parent_restore_and_dump_ms=timed(lambda: restore_parents(True), rounds))
    return dict(workload="linear log" if linear else "branching log",
                count=len(tips), initial_bytes=len(start),
                switches=sum(x["parent"] != x["seq"] - 1 for x in trace),
                prev_tail_events=sum(len(b) - log.common(a, b) for a, b in zip(old, tips)),
                parent_tail_events=sum(len(b) - len(a) for a, b in zip(parents, tips)),
                setup=phases, results=cases)


_SPAN = Struct(">II")


def span_pack(base, target):
    """Single-change baseline. Store common edge lengths and the exact middle."""
    n = min(len(base), len(target))
    if base == target:
        return _SPAN.pack(n, 0)
    view = memoryview(target)
    left, hi = 0, n + 1
    while left + 1 < hi:
        m = (left + hi) // 2
        if base.startswith(view[left:m], left):
            left = m
        else:
            hi = m
    right, hi = 0, n - left + 1
    while right + 1 < hi:
        m = (right + hi) // 2
        if base.endswith(view[len(target)-m:len(target)-right], 0, len(base)-right):
            right = m
        else:
            hi = m
    return b"".join((_SPAN.pack(left, right), view[left:len(target)-right]))


def span_restore(base, patch):
    left, right = _SPAN.unpack_from(patch)
    view = memoryview(base)
    return b"".join((view[:left], memoryview(patch)[_SPAN.size:], view[len(base)-right:]))


def zdict_pack(base, target):
    encoder = zlib.compressobj(1, zdict=base[-32768:])
    return encoder.compress(target) + encoder.flush()


def zdict_restore(base, data):
    decoder = zlib.decompressobj(zdict=base[-32768:])
    return decoder.decompress(data) + decoder.flush()


def byte_case(title, documents, rounds):
    """Include per-pair base indexing on all byte-delta calls."""
    pairs = list(zip(documents, documents[1:]))
    cases = []
    for name, pack, unpack in (
            ("one splice", span_pack, span_restore),
            ("zlib 1", lambda _, t: zlib.compress(t, 1), lambda _, p: zlib.decompress(p)),
            ("zlib 1 + base", zdict_pack, zdict_restore),
            ("aligned zlib 1", ctl.aligned_pack, ctl.aligned_unpack),
            ("byte delta", binary.encode, binary.decode)):
        patches = [pack(a, b) for a, b in pairs]
        for (a, b), p in zip(pairs, patches):
            require(unpack(a, p) == b)
        encode_ms = timed(lambda: sum(len(pack(a, b)) for a, b in pairs), rounds)
        restore_ms = timed(lambda: sum(len(unpack(a, p))
                                       for (a, _), p in zip(pairs, patches)), rounds)
        cases.append(dict(method=name, bytes=sum(map(len, patches)),
                          encode_ms=encode_ms, restore_ms=restore_ms))
    return dict(workload=title, count=len(pairs),
                raw_bytes=sum(len(b) for _, b in pairs), results=cases)


def compare_case(seed, size, rounds):
    """Same-length equal/unequal forks with the last record independently built."""
    data = next(edits(Config(seed, 0, size)))
    root = log.load(data)
    a = root.append({"x": 1})
    b = root.append({"x": 1})
    c = root.append({"x": 2})
    x, y, z = a.dump(), b.dump(), c.dump()
    dx, dy, dz = (sha256(u).digest() for u in (x, y, z))
    require(x == y and x != z and log.equal(a, b) and not log.equal(a, c))
    count = 256
    def flat():
        return sum((x == y) + (x == z) for _ in range(count))

    def hashed():
        return sum((dx == dy and x == y) + (dx == dz and x == z) for _ in range(count))

    def persistent():
        return sum(log.equal(a, b) + log.equal(a, c) for _ in range(count))

    require(flat() == hashed() == persistent() == count)
    return dict(workload="exact equality", count=count * 2,
                bytes_per_log=len(x), bytes_ms=timed(flat, rounds),
                prehashed_bytes_ms=timed(hashed, rounds),
                shared_log_ms=timed(persistent, rounds))


def benchmark(seed=7, versions=96, pairs=16, size=65536, rounds=3, page_mib=1):
    if min(versions, pairs, rounds, size, page_mib) < 1:
        raise ValueError("Counts and document size must be positive")
    reports = [log_case(seed, versions, size // 2, linear, rounds)
               for linear in (True, False)]
    for sites in (1, 4):
        docs = list(edits(Config(seed, pairs, size, edit_sites=sites)))
        reports.append(byte_case(f"documents / {sites} site(s)", docs, rounds))
    rng = Random(seed)
    noise = [rng.randbytes(size) for _ in range(pairs + 1)]
    reports.append(byte_case("unrelated binary", noise, rounds))
    reports.append(bench_paged.run(seed, pairs, rounds, timed, page_mib << 20))
    return dict(python=sys.version.split()[0], zlib=zlib.ZLIB_RUNTIME_VERSION,
                seed=seed, rounds=rounds, size=size, reports=reports,
                comparison=compare_case(seed, size, rounds))


def display(report):
    print(f"Python {report['python']}   zlib {report['zlib']}   seed {report['seed']}")
    print(f"Batch medians over {report['rounds']} rounds in ms after one warm-up.")
    for group in report["reports"]:
        print(f"\n{group['workload']}   {group['count']} transitions", end="")
        if "raw_bytes" in group:
            print(f"   {group['raw_bytes']:,} raw target bytes")
        else:
            print(f"   {group['initial_bytes']:,} initial bytes   {group['switches']} switches")
            print(f"  new records from previous {group['prev_tail_events']}, "
                  f"from retained parent {group['parent_tail_events']}")
        print(f"{'method':<20} {'bytes':>12} {'encode':>11} {'restore':>11}")
        for r in group["results"]:
            read = "-" if r["restore_ms"] is None else f"{r['restore_ms']:.3f}"
            print(f"{r['method']:<20} {r['bytes']:12,} {r['encode_ms']:11.3f} {read:>11}")
        for name, value in group.get("setup", {}).items():
            print(f"  {name} {value:.3f}")
    cmp = report["comparison"]
    print(f"\n{cmp['count']} exact comparisons of {cmp['bytes_per_log']:,} bytes")
    for key in ("bytes_ms", "prehashed_bytes_ms", "shared_log_ms"):
        print(f"  {key} {cmp[key]:.3f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--versions", type=int, default=96)
    parser.add_argument("--pairs", type=int, default=16)
    parser.add_argument("--size", type=int, default=65536,
                        help="approximate starting document size in bytes")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--page-mib", type=int, default=1,
                        help="MiB per fixed-size snapshot in the known-write control")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    args = parser.parse_args()
    report = benchmark(args.seed, args.versions, args.pairs, args.size, args.rounds,
                       args.page_mib)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        display(report)


if __name__ == "__main__":
    main()
