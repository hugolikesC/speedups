# Overlapping range summaries with additive offsets

A fixed queue asks for reductions over half-open intervals of an immutable sequence. A common cut lets many requests share a scan. That approach can break down when short requests split a group of long overlapping requests. The alternative here is to make the shared part of each reduction safe to repeat. Then two overlapping windows can cover a range even if no other request has the same endpoints.

`improved(payload)` accepts a kind, a tuple of rows and a tuple of valid intervals as one triple. It returns a tuple in request order, including duplicate replies and `None` for empty intervals. It builds and releases its own index on each call.

## Making overlap exact

Suppose two windows cover consecutive pieces AB and BC. Joining their summaries in order computes ABBC. If summarizing BB gives the same effect as B for every shared piece, associativity reduces this to ABC. This is the idempotence property used by overlapping sparse tables. Commutativity is unnecessary.

* **Audio.** Absolute peak is idempotent under maximum. Squared energy is additive, so a prefix difference counts each complete tile once. For samples (3, −4, 1), both overlapping pairs have peak 4. Their energies sum to 42, but the energy of the full range is 26.
* **Jobs.** Each tile has duration d and earliest finish e from zero. Starting at nonnegative time t gives max(t + d, e) by induction over the releases. Let P be prefix duration with P[0] = 0. Store the maximum key e − P[r + 1] for tile r. For tiles i through j − 1, the duration is P[j] − P[i]. Each tile forces a finish of at least its e plus the duration after it. Composing the tile functions gives exactly P[j] plus the largest stored key in the range. The first tile already accounts for starting at zero. This permits overlapping maxima even though overlapping schedules themselves would double work.
* **Paint.** A stroke sequence overwrites a fixed set of pixels with fixed values and preserves the others. Applying that entire sequence twice has the same effect as applying it once. Combine masks by union, keeping a left pixel only where the right mask is clear. Operand order matters.

The same decomposition could summarize a history of document formatting edits. Count the bytes of editing commands by prefix difference and compose the last assignment to each style field in order. Relative adjustments such as increasing a font size are unsafe to repeat without a separate reduction.

## Two scales of windows

Let W be the distance from the smallest start to the largest stop, Q the number of requests, and D their summed length. Sparse work with D at most W goes directly to scans. Otherwise use the greatest common divisor of endpoint offsets if it gives a tile size above one and at most 4Q tiles. Failing that, use the larger of one and floor(W / Q). Summarize each complete tile once. At most two partial edges per request require raw scans. Combine them with the middle using the original operation in order.

For m complete tiles, choose s as the greatest power of two no larger than the bit length of m. Store summaries for lengths 1, 2, 4 and so on through s at every start. Above s, double only groups of s aligned tiles. No level exceeds the longest request. For a middle shorter than 2s tiles, take the largest power of two that fits, once from each end. For a longer middle, use that same rule on its complete aligned groups. If either edge is unaligned, add a length-s window flush with that edge. There is at least one complete group. Each added window stays inside the requested middle and reaches the aligned coverage. The overlap proof applies at every join. At most four stored summaries suffice.

Unaligned tiles give m at most 2Q. The aligned grid has no partial scans. With the other tile size, edge work totals O(W + Q). The low levels have O(m log log(m + 4)) entries. The upper levels have O((m / s) log(m + 1)) entries, hence O(m). Discovery, setup, lookups, conversion, output and release together take O(W + Q log log(Q + 4)) work under bounded integer costs. Extra space including slice temporaries is bounded by the same expression. The queue and returned answers alone take O(Q) space.

## Shortcuts and prior methods

The shared range scan method sorts requests into groups. The exact witness and dense boundary method uses global audio peaks, suffix job maxima, an aligned audio grid and paint tables around a cut. This implementation borrows common cuts, alignment, witnesses and the release-time transformation. The sparse table and prefix differences are standard techniques. The two-scale index bounds the work when the simpler tests fail.

* Identical spans can share one answer. A final full stroke determines a nonempty paint result. Dense jobs and paint with a common boundary use directional tables if W is at most 16Q. Other paint batches try at most 1 + floor(W / Q) final strokes per request before falling back if coverage is insufficient.
* Aligned audio with at most 4(m + Q) requested tiles scans tile peaks and subtracts energy prefixes. For unaligned dense audio, each half supplies a peak position. A request containing it is certified if it stays within that half or the peak also dominates the other half. Uncertified slices may consume at most W samples in total before the call switches to the index. Failed probes add O(W + Q) work.
* On the two checked seeds, the regional witnesses covered all 96 candidate audio spans per seed. The schedule and stroke batches each admitted a common cut. The aligned audio batches used 64 tiles for 120 requests each. These are favorable cases for existing techniques. None required the two-scale fallback.

## A difficult queue and a loss

For 1,024 rows, ask for a singleton and the interval from i up to 511 exclusive at every start i from 0 through 127. Add the final singleton at 1,023. Use ascending audio samples, unit jobs released at three times their index, or strokes confined to the low 64 pixels. The singletons split greedy groups. The long requests miss both global peaks, the suffix finish witness and the midpoint. Scaling these proportions gives quadratic rescanning by the greedy and witness methods.

For these 257 requests, direct scans cover 57,409 row positions, greedy groups cover 57,281, and the fixed 32-row index covers 7,105 before its block joins. The new fallback covers 1,023 positions in tiles and 385 in edges, then uses 1,154 index construction joins. Each reply needs at most three index joins and two edge joins. These are structural counts. Audio also builds powers and prefixes, probes two maxima and consumes 1,024 uncertified sample positions before falling back. Its tile scans make separate peak and energy passes. The failed paint tail probe reads five strokes. Array construction, arithmetic, endpoint checks and tuple allocation also cost work. The counts do not predict elapsed time.

A checked counterexample cycles through three disjoint masks covering the strip in three strokes. For all 193 length-64 windows of 256 strokes, a reverse scan needs only three rows per reply. The tail budget is two, so the index gets built and will likely cost more. Large empty gaps, a few dense overrides and very large integers can also change the tradeoff.

## Verification

Run `check.py` with the reviewed original and rival Python modules as its two positional arguments. It imports both, so inspect them before use. It checks the direct scan, fixed blocks, shared scans, independent rival and new implementation against a separate full reference, including nested types, order and saved answers. Seeds 1 and 2, edge cases, conflicting writes, large integers and the difficult queues gave 231 payloads and 15,030 replies per implementation.
