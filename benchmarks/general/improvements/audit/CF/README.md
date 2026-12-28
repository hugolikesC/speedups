# When every position changes but only one change lasts

A dispatch planner might preview a late replacement at each stop, restoring the original before trying the next one. A layout editor could preview a line break at successive positions in a paragraph. A data review tool could try lowering one reading at a time. In each case the planner needs every intermediate result, including the restoration.

The batch analysis bounds each position using all versions the position can take. That is a safe way to remove impossible decisions. It loses information about which changes can coexist. In the examples below every position needs a slot according to the bounds, yet each answer depends on at most one deviation from the baseline.

## Reproducible stress test

For n equal to 128 or 256, visit the even indices followed by the odd indices. At each index i apply one replacement, then restore the original. There are 2n edits and 2n + 1 answers. All positions are editable, so there are no frozen runs to compress.

* **Schedules.** The baseline has unit jobs released at zero. Replace job i with a two-unit job released at n + 2i + 1. Completion changes from n to 2n + i + 2. Each position can force a wait, since the earliest arrival there is i. No later position always forces a wait. Every position heads a group. The altered release changes the finish even in the final group whose duration is handled separately.
* **Byte lines.** Start with n single-byte letters and replace one letter with LF. The longest line changes from n to the larger of i and n − i − 1. Every site can contain LF. On each edit the no-LF flag changes throughout the path to the root. The tree has n sites plus one final gap.
* **Readings.** Start at the largest unsigned 32-bit level everywhere and replace one value with zero. All lower bounds are zero and all upper bounds are maximal. A single section survives. Its minimum changes through every ancestor even at index zero, where the reported fall stays zero.

The tree stops when a complete summary is unchanged. The arguments above rule out an early stop on this family. With s leaves, the padded height is the ceiling of log base two of s. The build uses one join per internal node, and each edit uses one join per level.

| Operation at n = 256 | Tree build | Tree updates | Prefix and suffix build | Preview updates |
| --- | ---: | ---: | ---: | ---: |
| Schedules | 255 | 4,096 | 512 | 512 |
| Byte lines | 511 | 4,608 | 512 | 512 |
| Readings | 255 | 4,096 | 512 | 512 |

The first two columns count internal tree joins derived from the implementation. The last two count joins in the demonstration. Their costs differ. The text tree also assembles 257 leaves at setup and one leaf per edit. The counts omit that work, classification, equality tests, fragment processing, storage and writing all 513 answers. They cannot establish an elapsed-time advantage.

## A guarded alternative

The demonstration in `audit.py` first checks whether each version differs from the initial sequence in at most one position. Keep the index of that position, if any. A write equal to the baseline clears the index only when it restores that same position. A different value at a second position disqualifies the entire batch. Repeated edits at the active position are safe.

On a qualifying batch, summarize the baseline to the left and right of each position. If the changed position is i, the exact sequence consists of its original prefix, the new record, and its original suffix. Two ordered joins suffice by associativity. A reset returns the initial answer. A no-op elsewhere preserves the previous answer.

For n records and q replacements the demonstration does one eligibility pass over q edits, creates n baseline summaries, builds both tables with 2n joins and replays q edits with at most two joins each. The resulting work is O(n + q) for fixed-cost records. Storage is O(n + q) including output. Text adds byte scans and comparisons, and large integers add arithmetic costs. Ordinary cumulative edits may disqualify this path on the second change. A late rejection can waste a whole eligibility pass. A practical caller should fall back to ordinary batch analysis on rejection and skip the extra tables for very short histories.

The same principle applies to a product configurator that previews one component substitution at a time. It requires a stable baseline, fixed positions and an associative summary that retains all information needed at the joins. A forward-only consumer would need a different plan if multiple substitutions could become active later.

## Correctness checks

Supply the reviewed original and proposed modules as the two arguments to `audit.py`. Inspect both sources first, since importing Python executes module code. The reference recomputes schedules by summing work backward, scans text byte by byte and computes drops using a reverse suffix minimum. Each complete reply must be a plain tuple of plain integers in the original order. All replies are checked again after the remaining calls.

The audit enumerates two-record inputs and every pair of replacements over small alphabets. It repeats these histories with neutral padding and five prefix no-ops, checking that only the five extra baseline answers appear. Zero-duration jobs released at zero, trailing LF fragments and trailing maximum readings preserve the respective scores. The extra touched positions keep the extended histories from collapsing during compaction.

Further cases cross the 48-record, 64-site, 128-score and frozen-run thresholds. They exercise empty input, large releases, adjacent and embedded line breaks, tied maxima and unsigned endpoints. The single-deviation demonstration is checked against the same reference whenever its guard accepts.

The full methods agreed on 29,651 scores across 4,771 payloads. The shortcut accepted 3,460 histories and declined 1,311. These counts describe the constructed tests and give no estimate of how often a real queue would qualify.
