"""A real local workload. Build ordered size and CRC tables for zlib chunks.

The general executor competes with two workload-specific implementations.
All three select exactly the same chunks and compute each selected chunk once.
"""
from __future__ import annotations

import argparse
import asyncio
import random
import zlib
from concurrent.futures import ThreadPoolExecutor
from statistics import median
from time import perf_counter

if __package__:
    from .execution import run
    from .planning import Node, build_plan
else:
    from execution import run
    from planning import Node, build_plan


def sample(kib=64):
    """Four groups with uneven sizes and a mix of repeated and random bytes."""
    rng = random.Random(19)
    return {
        f"group{g}": tuple(
            rng.randbytes(kib * 256 * (1 + i % 3)) * 4
            if (i+g) % 2 else rng.randbytes(kib * 1024)
            for i in range(4)
        ) for g in range(4)
    }


def entry(packed):
    return len(packed), zlib.crc32(packed)


def pack_entry(block):
    return entry(zlib.compress(block))


def specific(groups, names, pool=None):
    """A direct loop or fused thread pool map. Both skip unrequested work."""
    unique = tuple(dict.fromkeys(names))
    blocks = [block for name in unique for block in groups[name]]
    rows = iter(map(pack_entry, blocks) if pool is None else pool.map(pack_entry, blocks))
    tables = {name: tuple(next(rows) for _ in groups[name]) for name in unique}
    return tuple(tables[name] for name in names)


def compile_groups(groups):
    nodes = []
    payloads = {}
    for group, blocks in groups.items():
        children = []
        for i, block in enumerate(blocks):
            packed, row = f"pack/{group}/{i}", f"row/{group}/{i}"
            nodes.extend([Node(packed, duration=len(block)), Node(row, (packed,))])
            payloads[packed] = block
            children.append(row)
        nodes.append(Node(group, tuple(children)))
    return build_plan(nodes), payloads


async def tables(plan, payloads, names, pool, limit, policy="critical"):
    loop = asyncio.get_running_loop()

    async def worker(key, inputs):
        if key in payloads:
            return await loop.run_in_executor(pool, zlib.compress, payloads[key])
        if key.startswith("row/"):
            return entry(next(iter(inputs.values())))
        # Worker inputs follow the job's declared dependency order.
        return tuple(inputs.values())

    report = await run(
        plan, worker, limit=limit, policy=policy, targets=names,
        keep_intermediates=False,
    )
    if not report.ok:
        raise RuntimeError(f"compression failed: {report.errors}")
    return report.results()


async def benchmark(limit=2, repeats=5, kib=64):
    groups = sample(kib)
    wanted = ("group3", "group1", "group3", "group0")
    plan, payloads = compile_groups(groups)
    expected = specific(groups, wanted)
    methods = ("direct", "pool", "levels", "fifo", "critical")
    times = {method: [] for method in methods}
    with ThreadPoolExecutor(max_workers=limit) as pool:
        # Warm the same pool for every parallel approach.
        if specific(groups, wanted, pool) != expected:
            raise RuntimeError("warmup result mismatch")
        for rep in range(repeats):
            offset = rep % len(methods)
            for method in methods[offset:] + methods[:offset]:
                start = perf_counter()
                if method in ("direct", "pool"):
                    result = specific(groups, wanted, pool if method == "pool" else None)
                else:
                    result = await tables(plan, payloads, wanted, pool, limit, method)
                times[method].append(1000 * (perf_counter() - start))
                if result != expected:
                    raise RuntimeError(f"ordered output mismatch in {method}")
    size = sum(map(len, (b for key in set(wanted) for b in groups[key])))
    print(f"{size:,} bytes in 12 chunks, {limit} threads, {repeats} repetitions.")
    print("Four requested tables in order, including a duplicate. All methods agree.")
    print("Median wall time (ms), warm pool and prebuilt plan, selection included.")
    for method, samples in times.items():
        print(f"{method:>10} {median(samples):8.3f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--kib", type=int, default=64, help="base block size in KiB")
    args = parser.parse_args()
    if min(args.limit, args.repeats, args.kib) < 1:
        parser.error("limit, repeats and kib must be positive")
    asyncio.run(benchmark(args.limit, args.repeats, args.kib))
