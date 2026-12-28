# Skipping unchanged input while stream states still differ

One edit can affect the state at every later byte. For example, changing a service time by two ticks can add two ticks to the wait of every later arrival. If 500 more jobs arrive before the queue can drain, that part of the change contributes 1,000 ticks. A single multiplication handles all 500 once we know the queue stays busy.

The reusable idea is to index where the rule for updating state can change. In between those events, use a formula for the whole span. A reference state and a revised state can differ throughout a span. The index must certify that the formula remains valid for the revised input, including the last byte consumed.

## Sharing and discovery

This uses exact duplicate grouping from common prefix and suffix factoring, and big-endian XOR from exact-state replay. Fixed-block memoization uses the incoming state and the next block as a key. Exact-state replay restarts at an edit, proceeds byte by byte and can rejoin at the first equal state. The code here instead searches for a queue threshold, a line boundary or a change of color. All three cases require a separate rule for advancing across a span.

Each distinct byte string of at least 32 bytes goes into its length group. A group can hold one indexed reference and one unindexed alternative. A sparse match to the alternative promotes it and replaces the old reference. This allows a new cluster after an outlier. The first match pays for construction. A displaced alternative runs independently. Answers are gathered by original input order, including duplicates. All state is local to one call.

An XOR identifies every changed position exactly, even among leading zero bytes. More than one changed byte per 16 input bytes disqualifies a match. A bit count above eight times that allowance is sufficient for rejection. Up to 24 differing bits are decoded by repeatedly clearing through the leading changed byte. Larger masks use a byte map and forward searches to limit total discovery work. A final end marker bounds the last interval.

## Queue

Save signed slack v at each arrival, defined as the reference backlog before the arrival minus the gap. Reference waiting is max(0, v). With incoming backlog difference d and unchanged input, both the waiting difference and outgoing backlog difference are

    max(0, v + d) − max(0, v).

For d unequal to zero this equals d whenever v is at least max(0, −d). Otherwise its magnitude strictly decreases. At an edit, adjust the first argument by the old gap minus the new gap, then add the service difference to the outgoing difference only.

Short propagations use these equations directly. For longer ones, build a segment tree of minimum slack over groups of 16 jobs. At aligned positions with at least 32 unchanged bytes left, the tree skips to the first group that could contract the difference, stopping at the next edit. Initial construction waits until a difference has persisted to an aligned position at least 16 jobs from the edit. A skipped span of length m adds m times d to the waiting difference. A group containing a possible contraction is inspected individually.

A substitution increases the absolute difference by at most 30 because both fields have range 15 and clipping at zero is nonexpansive. Thus D edits can cause at most 30D strict contractions on unchanged jobs. Each tree search reaches a contraction or the last partial group of its interval. With fixed group size, the repair work after linear indexing is O(D log(n + 1)) in the word model for n jobs. This includes a constant number of groups per contraction or edit. It excludes discovery. The final backlog equals the original final backlog plus the surviving difference.

### Independent queues

The exact-state replay control also recognizes a sufficient condition for no idle time by comparing the smallest service with the largest gap. Here a separate packed prefix sum tests the actual balances. The first increment is zero and each subsequent increment is the previous service minus the current gap. All unreflected prefix sums being nonnegative is necessary and sufficient for the unclipped recurrence to give every wait.

For example, services 10, 1, 2 and gaps 0, 8, 2 give waits 0, 2, 1. The short second service is covered by the existing backlog. This example illustrates the test. The implementation uses it only for lengths of at least 64 where at most four bytes per lane suffice.

Choose a power B of 256 with B − 1 greater than 8n(n − 1), the maximum possible total wait. Pack the increments most significant first in base B, adding B/2 to the first one. Call the resulting signed polynomial value X. Every biased prefix lies strictly between 0 and B − 1 because its deviation from B/2 is at most 16(n − 1). If Q packs the biased prefixes and p is the last biased prefix, telescoping gives

    B X = (B − 1) Q + p.

Integer division recovers Q and p exactly. Testing every lane's high bit detects a negative wait. On success, clearing those bits and reducing modulo B − 1 sums all waits without wraparound. The last unbiased wait plus the last service gives the final backlog. A failed test falls back to the ordinary recurrence. Layout masks and storage are reused for a single length at a time. Packing, integer conversion, division and reduction still traverse data.

## Paragraphs

Charge each positive width one extra column, including the first word. The budget is then 73. Zero and oversized words have charges above the budget. Charges above 73 may be capped at 255 for searching, since they cannot fit even alone within that budget. An oversized first word is admitted whole and its exact width is used for output.

A prefix sum and binary search locate the first word that cannot fit. At most 36 ordinary words can fit because every positive charge is at least two. Record the reference breaks and where each following line starts. At an edit, obtain the incoming charge from the preceding line start. Use the edited width directly and jump through unchanged words to the next edit or overflow. A zero always breaks. A positive overflow starts a line with that word, costing a break only when the previous line was occupied.

When the new line starts at an unchanged reference break, both continuations have the same state. Subtract the displaced reference breaks and reuse the suffix. Otherwise continue to the next event. This also handles a newly empty line before an oversized word. The index costs O(n) expected work. With E visited overflow or forced events, repairs use O(D log(n + 1) + E) expected work, including searches for the reference lines.

## Raster strips

Record the input start and encoded offset of each maximal color run. Keep the run to the left of an edit open in case it merges. Incorporate the new pixel, then advance in one step through the unchanged run to its right up to the next edit. A color change between two unchanged neighbors is a safe splice point because no output pair can cross it. Adjacent edits and edits exactly on boundaries stay together until such a cut or the end.

Accumulate true run lengths and split only when emitting. For instance, recoloring the center of 255 red pixels, one blue pixel and 255 red pixels to red gives two full red pairs and one red pair of length one. The reference scan is linear. Repairs need O(D log(R + 1) + L) work for R reference runs and L output bytes. Copying and final conversion are included.

## Checks and limits

With Python 3.10 or later, run check.py with the original trial.py and the independent competitor.py as its two arguments. It checks the direct, shared-end, fixed-block, exact-state and indexed implementations, including full types, order, unchanged inputs and retained replies. Both visible seeds and additional bounded cases covered 181 batches and 4,542 streams.

Each sparse batch below contains 16 streams, 14 distinct, with one shared 288-byte reference. The check reconstructs the replay control's byte visits from different incoming states or changed bytes. The last column counts at most one repair event per edited byte plus each reached line overflow, forced break or following run fragment. Queue entries conservatively allow every replayed byte before group skips.

| Seed | Operation | Edits | Replay byte visits | Repair event bound |
| --- | --- | --- | --- | --- |
| 1 | Queue | 26 | 127 | 127 |
| 2 | Queue | 28 | 197 | 197 |
| 1 | Paragraph | 24 | 227 | 64 |
| 2 | Paragraph | 28 | 181 | 65 |
| 1 | Raster | 29 | 130 | 58 |
| 2 | Raster | 26 | 132 | 52 |

These are different kinds of work. Each column excludes reference preparation, input hashing, change discovery, index probes and output assembly. The two independent queue batches each have 16 distinct streams outside this comparison. A packed prefix test can cost more than the simpler sufficient test on consistently congested queues.

One checked family has five 4,097-job queues with no gaps. First services are 16, 1, 2, 3 and 4, followed by service 16 throughout. Distinct backlogs never meet and the five streams have no common incoming-state and block key. Both fixed-block and exact-state replay process 20,485 job transitions. The index processes 4,097 reference jobs and four repairs of 16 jobs each. It also builds 257 group minima and 511 internal tree entries, performs four tree searches and inspects the full inputs for changes. This is a favorable propagation example.

Hashing, grouping, up to two XOR comparisons per distinct stream and decoding take expected linear work in total input bytes plus stream count. Extra storage includes the distinct inputs' dictionary entries, one length group's active index, temporary integers and all distinct answers. Searches and allocation can dominate small edits. A shifted insertion can defeat alignment, a paragraph can reflow to the end, and alternating colors can require an offset per pixel. On independent schedules that drain, the packed test adds work before the fallback. No timing or general speed advantage follows from the counts.

A further use is checking revised withdrawals from a finite reservoir. Away from empty and full, changing a withdrawal shifts every later level by a constant. Index both minimum level and minimum unused capacity to find the first possible clipping event. Up to that point the total stored volume over time changes by the shift times the interval length. This transfer requires additive inflow and withdrawal with fixed limits. Level-dependent leakage would invalidate the constant-shift argument.
