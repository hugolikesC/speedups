"""Compare bounded parallel independent, grouped and dynamically shared reads."""
import argparse
import asyncio
import hashlib
import json
import platform
import random
import statistics
import sys
import time
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from speedups import SingleFlight


def digest(block):
    return hashlib.sha256(zlib.decompress(block)).digest()


async def measure(blocks, keys, mode, slots):
    calls = 0

    async def load(key):
        nonlocal calls
        calls += 1
        return await asyncio.to_thread(digest, blocks[key])

    async def baseline(items):
        queue = iter(enumerate(items))
        output = [None] * len(items)

        async def worker():
            for i, k in queue:
                output[i] = await load(k)

        await asyncio.gather(*(worker() for _ in range(min(len(items), slots))))
        return output

    t0 = time.perf_counter()
    if mode == "independent":
        out = await baseline(keys)
    elif mode == "grouped":
        unique = list(dict.fromkeys(keys))
        answers = dict(zip(unique, await baseline(unique)))
        out = [answers[key] for key in keys]
    else:
        async with SingleFlight(load, concurrency=slots) as pool:
            if mode == "in_flight":
                out = await asyncio.gather(*(pool.get(k) for k in keys))
            elif mode == "batch":
                out = await pool.get_many(keys)
            else:
                raise ValueError(mode)
    return time.perf_counter() - t0, out, calls


async def main(options):
    n, size, repeat, slots = options.n, options.kib * 1024, options.repeat, options.workers
    if min(n, size, repeat, slots) < 1:
        raise ValueError("all dimensions must be positive")
    randomizer = random.Random(218)
    # A fixed pool of chunks is reused across keys when testing with many requests.
    sample = [randomizer.randbytes(size) for _ in range(min(32, n))]
    blocks = [zlib.compress(sample[i % len(sample)] + i.to_bytes(8, "big"), 1) for i in range(n)]
    correct = [hashlib.sha256(sample[i % len(sample)] + i.to_bytes(8, "big")).digest()
               for i in range(n)]
    report = {"python": platform.python_version(), "system": platform.system(),
              "architecture": platform.machine(), "workers": slots, "requests": n,
              "bytes_per_block": size + 8, "trials": repeat, "workloads": []}
    for distinct in sorted({min(8, n), max(1, n//4), n}):
        jobs = [i % distinct for i in range(n)]
        randomizer.shuffle(jobs)
        reference = [correct[i] for i in jobs]
        times = {method: [] for method in ("independent", "grouped", "in_flight", "batch")}
        calls = {}
        for r in range(repeat + 1):
            modes = list(times)
            randomizer.shuffle(modes)
            for mode in modes:
                elapsed, values, work = await measure(blocks, jobs, mode, slots)
                if values != reference or work != (n if mode == "independent" else distinct):
                    raise AssertionError((mode, distinct, work))
                if r:
                    times[mode].append(elapsed)
                calls[mode] = work
        medians = {mode: statistics.median(samples) for mode, samples in times.items()}
        report["workloads"].append({
            "distinct": distinct,
            "calls": calls,
            "median_seconds": {k: round(v, 7) for k,v in medians.items()},
            "speed_vs_independent": {k: round(medians["independent"]/v, 3) for k,v in medians.items()},
            "all_digests_match": True,
        })
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=256)
    parser.add_argument("--kib", type=int, default=128)
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--workers", type=int, default=4)
    asyncio.run(main(parser.parse_args()))
