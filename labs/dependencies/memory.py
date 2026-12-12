"""Peak Python allocations on independent producer, digest and join jobs.

Each producer returns a distinct 64 KiB byte string. Its only consumer
returns a SHA-256 digest, and the sole sink gathers every digest in order.
Planning and the reference computation happen outside tracing. Retained
producer bytes exclude the digests and Python object overhead.

For this graph, count a pair from producer start until digest completion.
Depth admits a producer only when no ready digest is waiting. At that
instant each outstanding pair occupies a slot, so a free slot leaves room
for one more pair within the limit. Only producer starts increase the
count. This holds with staggered completions. FIFO can start all producers
before any digest finishes. The pair bound implies no general byte bound
on allocations or references held elsewhere.
"""

import asyncio
import gc
import tracemalloc
from hashlib import sha256

if __package__:
    from .execution import run
    from .planning import Node, build_plan
else:
    from execution import run
    from planning import Node, build_plan


COUNT = 48
SIZE = 64 * 1024
LIMIT = 4
SOURCES = tuple(f"source{i}" for i in range(COUNT))
DIGESTS = tuple(f"digest{i}" for i in range(COUNT))


async def worker(name, inputs):
    if name == "join":
        return tuple(inputs[key] for key in DIGESTS)
    if not inputs:
        return bytes([int(name[6:])]) * SIZE
    data, = inputs.values()
    return sha256(data).digest()


async def measure(plan, expected, policy, keep):
    gc.collect()
    tracemalloc.start(1)
    try:
        report = await run(plan, worker, limit=LIMIT, policy=policy,
                           keep_intermediates=keep)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    if not report.ok or report.results(["join"]) != (expected,):
        raise RuntimeError(f"{policy} failed the ordered digest check")
    retained = sum(len(report.values[k]) for k in SOURCES if k in report.values)
    if retained != (COUNT * SIZE if keep else 0):
        raise RuntimeError(f"{policy} retained unexpected producer values")
    return peak, retained


async def main():
    if tracemalloc.is_tracing():
        raise RuntimeError("Run this demonstration without an existing trace")
    plan = build_plan([
        *(Node(k) for k in SOURCES),
        *(Node(d, (s,)) for s, d in zip(SOURCES, DIGESTS)),
        Node("join", DIGESTS),
    ])
    expected = tuple(sha256(bytes([i]) * SIZE).digest() for i in range(COUNT))
    print(f"producers={COUNT}  bytes_each={SIZE}  limit={LIMIT}")
    print("policy    keep_intermediates  peak_traced_bytes  retained_producer_bytes")
    for policy in ("critical", "levels", "fifo", "depth"):
        for keep in ((True, False) if policy == "critical" else (False,)):
            peak, retained = await measure(plan, expected, policy, keep)
            print(f"{policy:8}  {str(keep):18}  {peak:17d}  {retained:23d}")
    print(f"All {COUNT} ordered digests matched in every run.")


if __name__ == "__main__":
    asyncio.run(main())
