# Share preview decisions across unequal settings

A batch contains fixed content, initial settings and a sequence of assignments. Each assignment needs its own immediate preview. The return value contains all previews in order and the final settings. Every table, pending request and result belongs to one call.

The learned read tree reuses an answer when a renderer observes the same settings. The resolved argument cache goes further by selecting the effective inputs before lookup. This implementation keeps that second method and also shares work **inside** a calculation. The useful question is which integer inputs can lead to a different next decision given the current state.

A range is safe to merge if every member emits the same output and leaves the same state for the rest of the calculation. Induction then gives the same full answer. A weaker condition, identical decisions so far, allows sharing a prefix while retaining the outstanding parameter. The worker example needs this distinction. A later start can leave the first ten jobs unchanged and still affect the eleventh.

The implementation uses ordinary memoization, predecessor tables, an ordered sweep and finite state tables. Each renderer needs its own justification for the ranges. This is a specialization for pure previews with immutable replies. The worker sweep also assumes that the batch is available before results must be returned. It preserves the observation following every edit by storing a reference to that edit's result slot.

## Page layout

For positive word lengths, let P[i] be the sum of the first i lengths plus i. After the first admission test, the first line ends at the largest j with P[j] at most width + 1. On continuation from i the limit becomes P[i] + width + 1 − indent. Subtracting the two prefix positions charges exactly one separator per gap after removing the extra unit. A word that caused a break is always placed on the next line, even if its indentation alone would prevent a fit. The first word has a separate test and produces a break at zero when its length equals the width.

The resolved argument method binary searches these positions per line. Here a dense inverse table gives the rightmost fitting index at each integer address. A repeated terminal index covers overshoots. If the span exceeds 16 times the word count, the code first tries dividing all positions by their greatest common divisor. Every difference of positions is a multiple of that unit, so rounding each available capacity down to whole units preserves all comparisons. The first admission test still uses the original width. Identical pairs of normalized capacities share one layout.

For n words and reduced span D the dense table has 2D + 1 slots, used only for D at most 16n. Setup then takes linear work and each emitted break takes constant work. Sparse positions retain binary search. Zero lengths or negative indents use a scalar scan because the leading space rule can become active again.

For example, words of lengths 63, 127, 191 and 255 repeated eight times have advances in multiples of 64. In a check with 192 widths from 256 through 447, four capacity pairs suffice. The rival used 3636 predecessor searches. The new method built 33 prefix positions, computed the common divisor, rescaled the positions, filled 161 inverse slots and made 69 inverse lookups. Both methods still process 192 edits and return 192 answers.

## Worker plans

The resolved arguments are the regular worker count and optional start. A start at zero is another regular worker with the next ID. During the initial assignments, the lowest free ID stays unchanged on a zero finish and advances on a positive finish. A single pass computes that prefix for all counts, ending once the largest requested pool is busy or the input ends.

For each count, group distinct extra starts in sorted order. Walk the schedule of regular workers. If the earliest regular availability is r, every pending start at or above r leaves the choice unchanged because regular IDs win ties. For an earlier start s, the extra worker takes the job. Its finish is max(s, arrival) + duration. All pending starts below r and at most the arrival therefore have the same emitted assignment and leave the same heap. Compute one suffix for that group. Starts after the arrival require their own finishes. A start that never wins shares the regular plan.

For m distinct starts the sweep pays O(m log m) sorting, one regular heap and a copy of the heap and prior assignments at each fork. A suffix of t jobs with c workers uses O(t log(c + 1)) heap work. Full plan tuples still cost one slot per job per distinct materialized plan. For a single request in a count group, the implementation dispatches the tail directly.

For example, two regular workers are busy until 40 and the next arrival is at 80. All extra starts from 1 through 39 win that assignment and produce the same finish. A start of 40 loses the tie. On the 18-job example with 42 requests, heap replacements fell from 756 to 44. Additional work included sorting 41 starts, scanning two initial jobs, heapifying two entries, two pushes and ten copied slots at forks.

## Gray previews

As in the resolved argument renderer, one quantization curve per level count supports byte translation without feedback. The last input mapping to bin j before clipping is floor((255j + 127) / levels). At 255 or more levels the quantized value of an in-range integer is itself. The rescaled rounding error is bounded by 127 / levels, strictly below half a unit. Without an offset the feedback then stays zero. With nonnegative feedback, offsets of at least 255 or at most −255 keep every pixel clipped to one endpoint, since the error reinforces that direction.

Let b include the current offset and propagated error. If |b| is at most 256, adding a byte gives x between −256 and 511. The difference between x and its output is at most 255 inside the byte range and at most 256 in the clipped tails. Thus the next bias is bounded in magnitude by |offset| + 32|feedback|, including floor rounding. If that bound is at most 256 the invariant holds from the first pixel onward.

The curve stores the central 256 outputs, 256 white bytes and 256 black bytes. Python negative indexing reaches the black tail. One lookup replaces the two clipping tests. At four or more pixels per table entry the code also builds a temporary 768-entry table of output and next bias pairs for that render. Other parameter ranges keep explicit clipping. The thresholds for dense allocation and transition setup are engineering choices. Pixel work remains linear on a new feedback render.

## Checks and limits

Run `check.py` with the original module and the resolved argument module as its two arguments. The checks compared full values, nested types, ordering, final settings and retained replies across five methods. The two visible seeds and additional checks covered 193 streams with 4671 previews. The following operation counts are derived from the requests and reference replies. They exclude interpreter and allocation costs.

| Batch | Seed 1 | Seed 2 |
| --- | --- | --- |
| Page edits | 426 searches replaced by 426 reads after filling 881 slots | 425 searches replaced by 425 reads after filling 979 slots |
| Width sweep | 1017 searches replaced by 1017 reads after filling 881 slots | 1063 searches replaced by 1063 reads after filling 979 slots |
| Worker edits | 704 to 564 heap replacements, 12 pushes, 156 fork copy slots | 660 to 528 heap replacements, 11 pushes, 147 fork copy slots |
| Gray edits | 972 feedback pixels covered by the invariant | 792 feedback pixels covered by the invariant |

Each page batch builds 65 prefix entries. Each worker batch scans five initial jobs and heapifies 14 entries in total. Both gray batches add 3072 padding bytes and use 18 translations. All methods pay for the complete output. With Q edits the new method uses O(Q) request or output references and up to O(Q) cache keys besides the rendered answers and working tables. All caches are released after the batch.

There are clear losing cases. A sparse layout check still required all 414 searches and added a divisor calculation. Forty early starts with distinct finishes caused forty heap forks and 160 copied slots. A high feedback example retained all 5720 guarded pixel steps and paid for unused padding. Small batches can favor the simpler resolved cache. None of these counts establish elapsed speed.

The same reasoning applies to a warehouse planner varying a shipment cutoff. Sorted release times define ranges that admit identical orders. A planner can group cutoffs in those ranges if downstream charges and routing depend only on the admitted orders. A fee computed from the precise cutoff would invalidate reuse of the final invoice, while the order selection could still be shared.
