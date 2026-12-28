# Batch the changed records across snapshot boundaries

A preview service receives a sequence of complete byte strings and must return a complete immutable answer for each one. Suppose two distant pixels change in an image strip. Rendering the interval between them can touch almost every pixel. Rendering each edit separately pays for many small calls. Here the service collects the two replacement pixels alongside the edits from other versions and converts the collection in one call.

This combines the original changed-span repair with the competing packed-record arithmetic. The transferable part is a stream of replacement records and a separate plan for where to put their outputs. The arithmetic kernels are specific to the three conversions. The same plan could collect changed sensor readings from successive telemetry exports, apply a fixed calibration and write a fixed-width status field per reading. It requires independent records, fixed input and output widths, one deterministic conversion for the job and access to the whole sequence before replying.

## Discovery and replay

* Identical consecutive inputs reuse the previous byte string. Empty outputs are valid.
* For equal lengths, disagreement at three sampled bytes can send the whole page straight to the batch. Otherwise a little-endian integer XOR identifies the first and last differing bits. Dividing their positions by the number of bits per record gives the enclosing record interval.
* If that interval covers at least 128 bytes and the number of differing bits is at most the record count in the interval, split its XOR bytes at runs of 64 zeros. Trim zero bytes from both ends of each remaining piece, skip empty pieces and round the boundaries outward to whole records. The thresholds control overhead. Neither is needed for correctness.
* On a length change, first check whether the shorter page is a prefix or suffix. Otherwise compare aligned starts, then aligned ends excluding the already matched prefix. The lowest differing bit of a big-endian XOR measures agreement from the right. A replacement can insert or delete records.
* Join the collected input slices, convert once, then consume the result in order. Whole-page entries take a complete result slice. Other entries replace one range of a mutable working copy or several disjoint ranges of equal lengths. Each changed version is saved as immutable bytes.

The XOR has zero bits exactly where the two inputs agree. A skipped gap consists only of equal bytes, and rounding outwards includes every record touching a differing byte. A 64-byte gap is wider than two records, so the rounded ranges stay disjoint. On resize the two preserved sections cannot overlap in either page because their combined length is capped by the shorter page. Each preserved record therefore has the same output at its new position. Concatenating inputs cannot change an independent record's answer. Starting from the empty answer, each replay step consequently constructs exactly the new output, and later edits cannot affect earlier replies.

## Packed conversions

The packed-record baseline keeps each RGB or stock triple in a 24-bit field. Here three strided slices transpose the batch into byte planes. Masking alternating bytes creates two sets of 16-bit lanes offset by eight bits. The result from each set occupies its original byte positions after extraction, so a bitwise OR interleaves them. An unused final lane has all inputs zero and produces zero.

For RGB the sum including rounding is at most (255 × 256 + 128 = 65408). The high byte gives luma without a carry to a neighbor. For stock the biased difference `512 + target - stock - inbound` lies in 2 through 767. Bit 9 selects the nonnegative deficits. Multiplying that flag by 255 keeps just the low byte for those lanes. For a batch of N triples the arithmetic uses two sets of roughly N-byte operands instead of one set of roughly 3N-byte operands. This trades more integer operations and three strided reads for shorter operands and a single N-byte output conversion.

For times the packed-record division and digit translation are retained. For a minute m from 0 through 1439, `17m + floor(m/16) + 7` exceeds `1024m/60` by `7 - m/240 - frac(m/16)`, positive and at most 7. The gap to the next multiple of 1024 is at least 1024/60. Shifting by ten yields the exact hour h. Adding 196h to m then packs h above the minute remainder in the same 16-bit lane. The masks exclude contributions from adjacent fields during shifts. Digit translation and strided writes format each output as `HH:MM`.

## Checks and limits

Run `python3 -B check.py trial.py competitor.py` with the two trusted source files as arguments. The checks compare full replies, exact types and retained answers from all five methods against a separate scalar decoder. The two seeds and additional cases cover 56 jobs and 2229 snapshots per method, including every valid minute, boundary values, partial record changes, empty pages, resizes and sparse gaps.

The table counts input records sent for conversion per complete job. Direct gives the total record count. The block column models misses in the 256-entry LRU of aligned 16-record blocks. Span includes its size and coverage cutoffs. Packed counts every page different from its predecessor. Batch counts the actual collected input. Counts exclude discovery, cache probes, copies and differences in cost per record.

| Input | Direct | Block | Span | Packed | Batch |
| --- | --- | --- | --- | --- | --- |
| RGB edits, seed 1 | 3456 | 528 | 203 | 3456 | 203 |
| Stock, seed 1 | 3584 | 560 | 155 | 3584 | 155 |
| Times, seed 1 | 3360 | 608 | 169 | 3360 | 169 |
| RGB edits, seed 2 | 3456 | 512 | 193 | 3456 | 193 |
| Stock, seed 2 | 3584 | 560 | 155 | 3584 | 155 |
| Times, seed 2 | 3360 | 592 | 167 | 3360 | 167 |
| Crossfade, either seed | 3456 | 3456 | 3456 | 3456 | 3456 |
| Varied distant edits, each operation | 25207 | 25207 | 25207 | 21006 | 4206 |
| Repetitive distant edits, each operation | 25207 | 60 | 25207 | 21006 | 4206 |
| Misleading probes, each operation | 1536 | 48 | 1536 | 1536 | 1536 |

For the varied distant edits, a 4201-record page changes at both ends, repeats, reverts, gains one record and loses it. The batch contains the initial 4201 records plus two, two and one. A repetitive page with the same edits favors block caching. Changing only the three sampled bytes twice forces 1536 conversions when the initial page plus the actually changed records would require 518.

The ordinary examples match the span method's conversion counts. For both seeds that method calls a scalar kernel 24 times for RGB edits, 28 for stock and 30 for times. Each job here makes one packed kernel call. That call still has to construct its masks and unpack the answers. Dense crossfades save no conversions and can lose to direct packed processing because of planning and copying.

Discovery still reads up to linear input bytes, including integer construction, XOR, population counts and gap scans. Output copies cost up to linear output bytes. The batch and plan require storage proportional to the collected records and the number of edits and snapshots, potentially the entire job. Whole-batch temporaries and delayed first output are costs relative to one-page processing. There is no improvement to worst-case linear work in total input and output size, and these counts do not establish a runtime advantage.
