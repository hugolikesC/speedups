# Memoization after removing fixed contributions and uniform shifts

A route planner can reuse a result when the entry fee, exit fee and price per intermediate cell all change independently. On a 6 by 6 right/down grid every path includes the two endpoints and nine other cells. Raising the entry fee by 6, lowering the exit fee by 2 and raising all other prices by 3 adds 31 to every path. The cheapest cost therefore rises by 31. Requiring the entire grid to shift uniformly would miss this reuse.

## What can be removed

First check an exact dictionary. For each new input, extract the part that determines the decisions and work out the additive part of the answer. Call the extracted bytes the body and its first byte the anchor. Store one answer per sequence of signed differences from the anchor, after subtracting the additive part. On a hit restore the current additive part. A miss runs the solver on the original input. Dictionaries live for one call and preserve the input order of all replies.

| Operation | Body | Additive part |
| --- | --- | --- |
| Room assignment | All start and finish times | Zero |
| Contrast mask | All pixels except four corners | Zero |
| Minimum toll | All cells except the endpoints | Entry plus exit plus nine times the anchor |

For rooms, a uniform shift preserves stable start order, all availability comparisons and every finish tie. The empty schedule always gives the empty tuple. For contrast, no interior cross uses a corner and the four neighbours gain exactly as much as four times the centre. For tolls, subtracting the endpoints and the anchor contribution leaves the minimum sum of differences on the nine internal cells. The stored cost may be negative. Changing path lengths, absolute deadlines or clipping an intensity can invalidate these arguments.

The same reasoning applies to minimum-cost production plans that pick exactly one option per stage. If setup and delivery costs are mandatory and all option prices change by one common amount, subtract the two fixed fees and one anchor price per stage. This requires unchanged feasibility rules and an objective that adds those costs.

## Encoding signed differences

Minimum subtraction with sampled lookups and wide-digit subtraction both exploit uniform shifts. The former scans for a minimum and can skip later matches. The latter represents every sample with 16 bits and discards its class table on a width change. Here a translation table encodes most differences in a single byte. No minimum or arbitrary-precision subtraction is needed for key discovery.

For difference d in −127 through 127, the first table emits d + 128. Other differences emit zero. A zero anywhere triggers a second translation of the whole body, appended to the first. This second table maps −255 through −128 to 0 through 127 and 128 through 255 to 128 through 255. Its other entries are zero. Each translation selects a 256-byte slice starting at 255 minus the anchor in a 511-byte table. Thus the lookup position for any sample is 255 + d.

A short key contains no zero. A long key contains a zero and splits into two equal halves. The first half identifies exactly which positions need the second half, so every signed difference is recoverable even across varying lengths. Equal keys imply that the bodies differ everywhere by the difference of their anchors. The converse follows by subtraction. For example, +128 and −128 would collide under arithmetic modulo 256. Their second bytes here are 128 and 127.

A body containing both 0 and 255 admits only shift zero. A new full-range schedule can go straight to its solver. On the two fixed-size grid operations the raw body itself serves as the key in this case. It contains zero and has the short length, disjoint from both translated forms. Retaining this key permits changes at the omitted positions.

## Solver details and costs

The schedule solver uses stable sorting and an earliest-finish heap. The route solver uses the wide-digit rival's six running column costs. The tile solver builds on its parallel arithmetic in 16-bit lanes. Adding 2048 to the threshold residual places each interior lane between 996 and 3036. Bit 11 selects passing pixels, including equality. The two outer columns receive the reserved value 1, which can be removed because valid pixels are 0 or 255. Widening a tile is needed only for an actual solve.

For a job with at least two rows there are two 511-byte tables plus an identity table. A translated body of length L costs one 256-byte slice, L translated bytes and a zero test. Escaping adds another slice, another translation and a concatenation. Projection, checks for both extrema, hashing, dictionary probes, answer construction and release also cost work. Under ordinary dictionary costs discovery is linear in total input bytes plus the number of rows, for a fixed byte alphabet. Space includes one exact entry per distinct row and at most one additional entry per projected shift class. Discovery has the same asymptotic order as the other shift methods.

## What the checks show

The checker compares complete typed replies against direct evaluation. It counts calls to the sampled and projected memoizers using the same underlying solvers. The wide-digit column models the distinct shift classes in each run of equal widths after removing exact hits. All rows in the table are nonempty.

| Inputs | Rows | Exact solves | Sampled solves | Wide-digit model | Projected solves |
| --- | ---: | ---: | ---: | ---: | ---: |
| Eight supplied jobs combined, seeds 1 and 2 | 672 | 464 | 221 | 221 | 221 |
| Two alternating schedule lengths after eight unrelated rows | 72 | 72 | 24 | 72 | 10 |
| Independent endpoint fees and internal shifts | 64 | 64 | 64 | 64 | 1 |
| Corner edits and shifts of the other pixels | 64 | 64 | 64 | 64 | 1 |
| Unrelated schedules spanning 0 through 254 | 100 | 100 | 100 | 100 | 100 |

On the eight supplied jobs the projected keys total 22,078 bytes with no escapes. The wide-digit method widens 45,400 bytes of key input counting both bytes per lane. The projected method also forms 9,742 bytes of grid bodies and takes 464 table slices totalling 118,784 bytes. These figures describe selected buffers, excluding intermediate concatenations, object overhead and solver work. There is no measured speed claim. On the last workload every key needs both translations and none saves a solve. Exact memoization or sampling is likely preferable there.

Run `python3 -B check.py trial.py competitor.py` with the two reviewed modules as arguments. Additional checks cover empty jobs, retained answers, all three-booking schedules over four ticks, room IDs above 255, all 511 signed differences, full-range bodies and the contrast threshold at every interior pixel.
