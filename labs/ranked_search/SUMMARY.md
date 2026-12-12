# Search distinct blocks once, even when priorities disagree

A snapshot has 512 pages. Recent edits, a maintenance list and watched regions suggest three orders. The fourth order, an ordinary scan, starts at page zero. Each order can answer the same question. Has any byte changed? We do not know which one will get there first.

Alternating four independent scans made **2,045 page assignments** on a miss. A shared plan assigned **512 pages in 31 range calls**. Every page was distinct. The saving came from retiring each location as soon as a search covered it. No answer from another snapshot was reused.

## A precise limit

Give each block the earliest position it occupies in any order. For every depth t, count the distinct blocks in the first t positions of all orders. Call the count U(t). The largest value of U(t) divided by t is the best possible deterministic worst-case factor against the best solo order, counting assigned blocks.

To see why, imagine a complete miss. Put the only match in the last block tested from that union. A solo scan could find it within t positions, yet any scheduler following the same failures must have covered at least U(t) blocks by then. Visiting blocks by earliest position meets the bound. Contiguous blocks can share a native call as long as the whole call finishes within the first block's budget. We charge even the unexamined part of the final range.

The measured priorities give a factor of **7/2**. Seven different pages occur in the first two positions. A match on page 385 takes seven assigned pages against two for the best individual order. A randomized plan improves the sharp expected factor to **45/17** by mixing the first 22 positions. Tests cover all 5,914 feasible earliest-position vectors through seven blocks and verify swap probabilities with exact arithmetic. The guarantee assumes the matches are fixed before the draw. Generating the draw takes time and an individual run may exceed that expectation.

## Results for two generated inputs

The [measurements](RESULTS.md) use synthetic inputs, eleven shuffled rounds and median process CPU times. The comparisons include native execution, fixed orders, a one-shot scheduler and a simple guard that checks suggested locations before falling back to a full native scan.

With one changed byte in page 128 of a 2,097,137-byte frame, a prepared plan took **0.80 µs**. Native byte comparison took 13.27 µs and the guard took 1.22 µs. Reading the priorities on demand took 1.80 µs. Building a plan and running it immediately took 11.24 µs. At page 384, the first priority guessed correctly and took 0.51 µs against 1.04 µs for the prepared plan.

The second workload looked for a negative inventory count among 65,525 distinct numbers. With the deficit in block 128, the prepared scan took **2.92 µs** against 8.88 µs for the guard, 133.67 µs for a direct loop and 513 µs for a full minimum. When the first block held the deficit, the loop won in 0.06 µs.

## When to skip the scheduler

Both misses favored native execution. On inventory the prepared scan used 678 µs against 519 µs and peaked at 128,616 additional traced bytes because the probe copied list slices. For a uniformly placed single hit, packing increased average charged work from 256.50 to 300.24 blocks. Fewer calls can mean more assigned work.

Preparing the 512-block schedule cost 13.39 µs. Short recommendations scale well because the compiler stores blocks promoted ahead of their ordinary positions. With three complete shuffled orders over 4,096 blocks, preparation took 2,631 µs. Simply interleaving and deduplicating the IDs took 594 µs.

Use this for exact existence questions on stable data when competing hints are useful and no one hint is reliable. It cannot promise the first occurrence or a universal time saving. The [proof](BOUNDS.md) gives the assumptions, the optimal ratios and the construction.

Run `python3 -B check.py` and `python3 -B bench.py` in this directory with Python 3.10 or later.