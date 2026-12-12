# Updating an ordered calculation after a batch of edits

Suppose a pipeline has 8,192 stages and a user edits 128 adjacent stages. The application needs the effect of the whole pipeline after each edit batch. Running every stage again is simple, but the vast majority are unchanged. The opportunity here is to save exact answers for consecutive groups and reuse them wherever the input stayed the same.

The key condition is associativity. Combining two neighboring groups must give the answer for their concatenation, regardless of parentheses. Their order can still matter. In this experiment an affine stage maps x to ax + b modulo 1,000,000,007. Doubling and then adding one differs from adding one and then doubling. A second example asks for the largest sum of a contiguous interval, allowing an empty interval. A group stores its total, best prefix, best suffix and best interval. An interval crossing a join uses the left suffix and right prefix. This small summary suffices to merge groups exactly.

`Aggregate` keeps a balanced tree. It collects the last write at each position and walks affected paths upward once per batch. Unchanged summaries can stop the walk. A compact cluster is handled in aligned slices. A widespread edit can trigger a rebuild of the remaining levels. `BlockAggregate` instead starts with small raw blocks, rescans touched blocks with a tight loop and maintains a tree over the summaries. We used 32 records per block. Both methods keep enough state to handle the next batch immediately, even when an edit leaves the current answer unchanged.

Use pure callbacks and immutable records. Equal summaries must be interchangeable for pruning. Ordinary floating-point addition can change when regrouped, so it usually fails the exactness requirement.

## Measurements

For 96 bursts of 128 consecutive edits, the blocked method inspected 15,264 records and made 1,141 upper tree merges on affine data. Repeated full scans read 786,432 records. Update time was 2.708 ms against 75.841 ms for a specialized rescan, 108.707 ms for a fold reusing projected leaves and 34.724 ms for a fixed tree updated one position at a time. A stronger competitor also rescanned blocks and kept a fixed point tree above them. It took 2.866 ms.

Including setup and result checks, those same bursts cost 3.633 ms for the blocked method, 76.591 ms for the specialized scan and 3.691 ms for the fastest control. That means a 21.08× gain over rescanning and a near tie with the strongest alternative. For maximum interval sum the corresponding times were 2.443, 26.961 and 2.847 ms, or 11.04× and 1.17×. With 16 batches of 256 consecutive changes, the blocked method beat the fastest setup-inclusive control by factors of 1.06 and 1.09 respectively. Small margins may reflect measurement noise.

## When to choose another method

One affine edit took 0.011 ms on the blocked structure after a 0.816 ms build. A ready point tree needed just 0.004 ms. Four full replacements favored direct scans for both operations. Repeated writes also fooled the blocked method. Each of four batches made 4,104 assignments to eight positions and finally restored every original value. Its length heuristic triggered four complete refreshes. Affine updates took 3.933 ms against 0.646 ms for the general tree, which detected all cancellations. For an integer sum, subtract the old value and add the new one. That simple rule took 0.649 ms on the burst workload against 1.141 ms for blocked updates.

## Reproduce

Run `python3 -B check.py` and `python3 -B bench.py --trials 7 > local.json` here. The recorded `results.json` uses CPython 3.15.3 on arm64 macOS. It reports medians after a warm-up, with method order shuffled each round. Every run builds fresh state, collects each result and checks it against an independent replay. Input generation and construction of expected answers are outside the timed methods. The tests also check ordering, ragged tails, cancellations and rollback on callback failure.