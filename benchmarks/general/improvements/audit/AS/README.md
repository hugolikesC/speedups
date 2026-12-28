# A short display range can hide a long sensor record

A chart requests one byte per time bucket, either the minimum or maximum reading. A cache that covers four times the visible row count can be useful when the view moves a few rows or changes modes. The cost can be much larger than that ratio suggests. A bucket may contain an arbitrary number of readings. **The cache can repeatedly reduce a large bucket whose result never appears in an answer.** This also matters when generating thumbnails for variable-size images or caching statistics for irregular log segments.

## Two ways to trigger the cost

Both examples use six nonempty byte strings and one-byte replies. Positions start at zero. Let W denote a large bucket's byte length and Q the number of repeated requests. Each four-row window uses scalar minimum and maximum reductions. Each reduction consumes all readings in its row.

* **Moving view.** Only row 2 contains W readings. Each other row holds one. Alternate requests for the minimum at row 1 and the maximum at row 4. The padded ranges are [0, 4) and [2, 6). Each request misses, yet both ranges contain row 2. Every response therefore costs two reductions over W + 3 readings, for a total of 2Q(W + 3) operands. The direct implementation consumes Q. No edits or repeated input copies are needed. Setting W and Q equal makes reduction work quadratic in their common value, while the entire input and output occupy linear space.
* **Stationary view.** Start with one reading in every row. Read row 1 once to create a window. In each of Q further requests, write the long bucket at row 2 and immediately overwrite it with a one-byte bucket. Read row 1, alternating modes. Every request after setup hits. Both writes repair both modes in the padded window, so the total is 8 + 2Q(W + 1) operands. Direct consumes Q + 1. The long bucket is shared across requests and never survives a commit. The full-replacement shortcut cannot remove these partial writes.

Here are the counts for W = 16384 and Q = 64. One operand means one byte of sensor input supplied to one scalar reduction.

| Pattern | Reply bytes | Direct | Paired window | Lazy cells |
| --- | ---: | ---: | ---: | ---: |
| Moving | 64 | 64 | 2097536 | 2 |
| Stationary | 65 | 65 | 2097288 | 2 |

The ordinary comparisons use plain bytes. A second diagnostic run uses a bytes subclass that records the length of each row when iteration begins. Its replies must match the same reference. The formulas are checked at three width and repetition combinations. These counts omit patch references, indexing, allocations, copied replies and cache bookkeeping. They describe scalar work in these examples and give no timing comparison.

## A possible guard

The included `lazy_levels` control keeps a dictionary per mode keyed by row position. A patch updates row references and drops both cached answers at every affected position. A requested cell is reduced only when missing. The latest overwrite therefore supplies every new value, and old replies remain independent byte strings. Only two distinct unchanged cells are requested in either example. This control pays for a row-reference directory, dictionary entries and a Python loop over every patch and output row. Uniform data with long, overlapping reads can favor the contiguous paired cache.

For a hybrid, use the lengths available on each byte string to cap speculative work. If the proposed padding contains more readings than the visible rows, narrow the rebuild to the visible range or use lazy cells. Treat expensive writes in the padded region as invalidations and keep their latest record references until requested. A size check made only at window creation misses the stationary example. Never discard the underlying rows when leaving cells uncomputed unless another structure can recover their current values.

## Independent checks

Run `audit.py` with the original module and improved module as its two arguments. The reference applies edits one position at a time, counts word starts and letters explicitly, inspects each reading and uses binary digits for bitmap projections. Checks compare every reply in order, require a plain tuple of plain bytes and recheck retained answers after later calls.

* For each record kind, enumerate all two-row sources over a two-record alphabet, every ordered pair of nonempty in-bounds patches over that alphabet and both starting modes. Exercise empty commits, reversed writes and reads in both modes.
* Force window crossings with eight and nine pending patches. Split simultaneous edits into silent commits, then verify the original visible answers. Exercise full replacements, partial overwrites and both sides of the small and bulk update thresholds.
* Check all triples from eight boundary byte values, odd and even sensor widths, ragged rows, windows near 64 rows, text blocks near 4096 lines, empty sources and 255-bit masks. Extend each adverse stream to reveal the hidden row in both modes before and after another silent overwrite.

Both primary implementations agreed with the independent reference on all 1597 generated jobs, totaling 10181 replies each. All 3748 retained tuples, including the extra lazy controls for sensor jobs, passed the final recheck. These finite tests leave other input combinations unverified.
