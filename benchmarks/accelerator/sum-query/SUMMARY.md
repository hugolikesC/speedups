# Can an ordinary Python sum repay its startup cost?

One expression in this study asks for the sum of `(a*b+c)*d` across four lists. A programmer can write four nested loops in a comprehension and get the right answer. At 96 entries per list, that short line has 84,934,656 terms. On one Apple Silicon Mac, the direct commands took 4.141 and 3.803 seconds. The [released query interface](../../../docs/sums.md) took 53.263 and 53.847 milliseconds, including the interpreter launch and exit. Those ratios of 77.74× and 70.62× came from an intentionally favorable example.

## What the shortcut computes

The [four-list control](control.py) gives us an answer we can check on paper. Multiply the sum of the first list by the sum of the second and the length of the third. Add the sum of the third times the lengths of the first two. Now multiply by the sum of the last list. Every occurrence of a value has exactly its original weight. Duplicates count separately and signs are preserved. At one entry per list the direct loop won both passes. At 16 the winner changed. At 64 the shortcut already repaid the startup cost by more than a factor of thirteen.

The general version accepts a small language of integer formulas, including filters between rows. A price can depend on two fields from the same row, so a planner cannot multiply their independent averages. It can keep the product together and sum it over that table. When two tables must agree on a field, the planner can aggregate by key. For an inequality it can look up a cumulative total at a boundary. These transformations can avoid an enormous intermediate result when the user only wants one number.

## How often it helped

We fixed the [test design](README.md) before opening a second set of 24 generated applications. Each ran at three sizes. On those 72 jobs the direct comprehensions took 1.366× and 1.323× the total time of the checked query. The checked version won just 17 and 26 jobs. Both statements are true because a few large calculations accounted for most of the savings.

For the 24 large jobs the ratios were 2.193× and 2.011×. Removing the slowest direct command from each pass lowered the large-job ratios to 1.934× and 1.798×. The totals depend on this job mix. Several direct loops stayed ahead even there. A selective comparison can reject rows near the outside of a loop before its inner work starts. The product of the table lengths can badly overstate the actual number of steps. In the smallest group, the direct version won 23 and 21 times. The middle group also favored the original loop in total. The proposed rule for a broad twofold win failed.

## What the clock includes

Every reading launches a separate process, reads the same prepared JSON file as its rivals, builds tuples and writes an exact integer. The accelerated version imports the portable 0.24.0 wheel, reads the comprehension as data and checks the rows. We took five readings per job and method, then summed their medians. All 5,160 replies matched the expected bytes. The second pass reversed the schedule and switched from CPython 3.13.18 to 3.15.3. Installation, preparing inputs and comparing replies are outside the clock. The system can retain file pages and installed bytecode.

On the familiar jobs we also measured 24 specialist programs written for their own formulas. Together they were faster than the general query in both passes. Skipping the general method’s row checks on valid inputs made little difference to the totals. The evidence favors keeping those checks enabled for ordinary use.

Read the [measurements](RESULTS.md) for individual losses. If an application already has an efficient implementation, time that code with the same inputs and output. When a simple loop visits a few rows once, the work saved may be smaller than the cost of loading a planner. When several lists multiply into millions of combinations and only a total is needed, a change in the calculation can pay for itself on the first request.
