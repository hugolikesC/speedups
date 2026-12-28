# When an unrelated reset breaks a batch

A final export may interleave edits to a large body with replacements of separate labels. The reverse planner closes its pending batch on every surviving reset. That is safe even if the reset touches none of the pending positions. It can also prevent almost all sharing of position vectors and repeated string work.

## A test with the same final answer

Take a body of W positions and K additional labels. Apply K dependent edits to the entire body. Immediately after each edit, reset a different label. Each label survives to the export, so the planner saves a separate copy of the W positions for every body edit. Moving the labels to the end of the script preserves every dependency and lets the planner save the body positions once.

The audit uses W = 96 and K = 64. It counts references in the saved position vectors returned by the preparation routine. It excludes descriptors, intermediate slices, the live list and the final tuple.

| Script | Saved batches | Saved position references |
| --- | ---: | ---: |
| Alternating edits and resets | 64 | 6,144 |
| Independent regions grouped | 1 | 96 |

The counts hold separately for paint, quotes and formatting. For numeric exports the interleaved vectors take W × K references even though the input and final output need only order W + K entries. Grouping also makes the numeric body eligible for packed arithmetic. Packing still has to gather, check bounds, operate on wide integers and scatter the result.

The formatting case starts with one character per line and adds one character at each end per pass. After pass j the length is 1 + 2j. The separate body writes therefore produce 96 × 64 × 66 = 405,504 characters across their successive results. With the wrappers combined, the body writes produce 96 × 129 = 12,384 characters. This comparison excludes assembling the combined prefix and suffix, intermediate concatenations inside each write and the identical label edits. It describes the requested string results, without estimating elapsed time.

## A possible change

The audit demonstrates a preprocessing step. Sort nonempty intervals by their left endpoints. Start a new group whenever the next left endpoint reaches or passes the greatest right endpoint in the current group. Touching half-open intervals have no positions in common. Then walk the original script in order, assigning each edit to its group, and concatenate the groups.

All edits that can affect a particular position lie in one group. Their order is unchanged. Each position therefore reads the same sequence of values, including every rounding and reset. Paint still uses the original absolute coordinates. This argument relies on independent positions, infallible operations and observing only the final export.

Sorting costs O(S log S) work and O(S) auxiliary space for S instructions. A single wide interval can connect every group. In that case this preprocessing adds work without changing the replay. A production implementation could reserve it for scripts with many short batches and repeated large selections. The same issue can arise when a report generator alternates translations of body text with overrides of individual footer fields.

## Verification

Run `audit.py` with the reviewed original and improved Python modules as its two arguments. The independent reference follows each position through the complete script and rounds from integer quotients and remainders. It compares the direct and improved results for tuple type, length, element type, value and order, then checks saved replies again.

The small enumeration covers every three-step choice of nonempty interval and reset flag on three positions for each application, with fixed parameters per step. The audit also checks regrouped scripts, overlapping intervals connected by a third edit, empty ranges, signed prices, all thousandths at a rounding boundary, late fallback, fragmented selections and a paint coordinate crossing 65,535. These are bounded checks of the specified implementations.
