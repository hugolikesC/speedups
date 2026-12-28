# How local checks show a report is still correct

From stop 8, a local train takes 4 minutes to reach a station 28 minutes from the depot. A new timetable extends that leg to 6 minutes. An express now takes 12 minutes to reach a station 20 minutes from the depot. The fastest journey still takes 32 minutes. The planner can reuse the minimum times for every stop. A report that also lists routes would need an update.

## Use the previous answer as a certificate

Run the ordinary solver once and retain its immutable output. List the conditions that make the answer correct. Check every condition an edit can affect, using the final values of the whole batch. All other conditions remain true. If the conditions determine a unique answer, passing the checks proves that the previous result is still exact.

This requires a deterministic solver without side effects, a current answer, exclusive access to a fixed-length list of immutable records and a complete set of replacements at valid indices. Commit every replacement even when reusing the answer. A failed or skipped check triggers a fresh solve on the updated list. A hidden input, a change of indexing or an extra output field can invalidate the proof.

## What has to be checked

Each stop on a ring has three outgoing links with nonnegative integer travel times. The depot has time zero. For each edited origin except the depot, add each new link time to the old time at its destination. The smallest sum must equal the old time at the origin. Summing the resulting inequalities along any route proves the old time is a lower bound.

A zero-cost cycle can satisfy the equations after its cheap exit disappears. At every edited stop except the depot, a cheapest next step must reach the depot or a stop with a smaller time. Follow an old shortest route until reaching an edited stop, take such a step and repeat. The remaining time drops between edited stops, so the journey reaches the depot at the claimed cost. This check can reject a safe change involving a zero-cost connection.

For a dispatch queue, sort by priority and break ties by original position. Find each edited job by binary search in the old order and compare it with its neighbors. With priorities 20 and 10, setting either alone to 15 preserves the order. Changing both to 15 puts the first job ahead. Testing edits in isolation would miss that reversal.

A greedy line break is valid if the line fits and the next word would overflow it. Check the line containing the edit. If the first word changes, check the preceding line too. In 72 columns with one separating space, words of widths 70 and 2 need separate lines. Reducing the second width to 1 lets both fit.

## Observed work and limits

In `experiment.py`, each two-call example starts with 1,024 records and makes one edit that preserves the answer. The two direct solves read 6,144 travel links. Reuse required 3,072 link reads and five extra probes, one edited record and four previous times. Dispatch and wrapping each went from 2,048 solver reads to 1,024, with 28 and 47 extra probes respectively. Count each input or answer read, edit pair and batch lookup as a probe. Both methods pay for committing the edit.

There is no training pass or extra index. Checks need constant workspace. Retaining the answer can cost one integer slot per record. The original policy skips verification if the probe bound exceeds half a scan. In four travel calls with three failed checks, both methods read 12,288 links and verification added 45 probes. Counts omit allocation, arithmetic and interpreter costs.

## Applying the idea elsewhere

`trial.py` checks survey corrections against an upper clearance profile, revises travel times as services change and updates line breaks in catalogue text. Profile and layout repairs can start from the failed checks. A dispatch queue with frequent priority changes tests the cost of fallback. Each application needs its own proof that the checks cover every effect of an edit.
