# Memoizing a calculation by the fields it actually reads

A renderer estimates pixel coverage by testing 64 points against a circle. Several output channels need that count. Each row has a serial number, a slot number and a selector for two sets of circle parameters. Serial numbers are unique. Slots can change between batches.

Suppose the selector chooses the first set, with center (10, 8) and radius 12. A later row with the same selector and three values can reuse the count even if every other field changed. The renderer uses the current row to finish each channel in request order, including duplicates. Rows with no requests skip the calculation.

## Why a trace is sufficient

In `experiment.py`, a function accesses its row through a reader. On a miss, it logs up to five field indices and values in order. Each later request checks the saved values against its own row, rejecting a candidate on the first mismatch. This works even when a value determines the next index to read.

For a deterministic function, matching the first read reproduces the state that chose the next read. Repeating this argument through the complete trace proves that the answer is identical. Calls must be sequential. A pure function reads immutable rows with the same schema. Every field must be safe to inspect in any order. Every changing dependency must pass through the reader. A hidden change to the sampling grid breaks the proof. Replace the cache when the function or its fixed environment changes.

## Paying for reuse

The cache starts empty. A new trace of up to four reads enters one of two trial slots. A fifth read rules out admission. A hit in a trial slot promotes its entry to one of four protected slots, evicting the oldest if needed. A stream of unique misses cannot evict protected work. Each lookup checks protected entries first and can make up to 24 field comparisons. The cache holds 24 index and value pairs and six results at most, all bounded integers, plus temporary recording space.

After twelve consecutive misses, the program skips lookup and recording for 36 active rows. This limits wasted checks on changing data. It can also miss a sudden return to familiar settings.

## What the demonstration counted

The mixed example used 16 batches. Each batch contained nine active rows drawn from four recurring settings and seven with new settings. Finding the 256 active rows required checking all 32,768 rows. The driver compared all 512 ordered outputs with direct evaluation. It repeated this test for circle coverage, paragraph line counts and an inventory simulation. The three calculations shared the same field access pattern.

Each calculation took 512 calls when evaluated per output. Sharing the result within each active row took 256. A six-entry least recently used cache took 176. Keeping the protected cache across batches took 116, with 140 hits in 256 requests. The policy required 1,025 candidate probes, 1,830 validation reads, 464 recorded pairs and 234 list insertions or removals. These counts describe one workload. The avoided calculations must justify cache setup and maintenance.

A high hit rate alone can mislead. For a function that reads one field, 254 hits in 256 requests still required 382 validation reads plus two function reads, against 256 reads with sharing within rows. Cycling through five settings, each used twice in a row, forced 128 calls in 256 requests, compared with five for least recently used replacement.

## Reusing comparison outcomes

The programs in `trial.py` explore a related case where two limits affect decisions only through threshold comparisons. A limit that meets a requirement gains a lower bound. A failed test gives an exclusive upper bound. Within both ranges, the same decisions recur. The programs paginate text as a frame changes size, select jobs under CPU and memory budgets, and detect pulse starts while adjusting trigger and reset levels. The adverse case changes job budgets widely to challenge reuse.
