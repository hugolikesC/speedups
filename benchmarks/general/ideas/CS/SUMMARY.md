# Reordering filters with at most one extra check per row

A meeting scheduler asks whether twelve people can all attend. Eleven often share a calendar conflict. A conflict for the first person rules out a slot immediately. When that person is free, asking the twelfth person next can expose a different conflict before the scheduler queries the other ten calendars.

This is a short-circuit conjunction. A row passes if and only if all checks pass. Evaluation stops at the first failed test. Count how often each check stops the scan. A check can fail frequently yet never stop a scan because an earlier check catches the same rows. Even a check that would reject every row can remain invisible if earlier checks always decide the result.

## Learning from a sample

In `experiment.py`, each block of 512 rows starts in the caller's original order. Use the first 32 rows as a sample. Tally the check that stops each scan and count passes separately. Keep all 32 answers. Sampling requires no extra predicate calls and leaves skipped checks alone.

Sweep the list once from right to left. Swap adjacent checks when the one on the right stopped more rows. Add the difference in their counts to a running sum. Use the resulting order on the rest of the block if that sum reaches 32. Start fresh on the next block. Keep the original order for blocks shorter than 128 rows or lists with fewer than 2 or more than 512 checks.

## What the sweep guarantees

Every rejected sample row must still fail by the new position of its first failed check. Charge it that many calls. Charge passing rows the full list length. These charges give the exact original cost and an upper bound for any proposed order. Each swap lowers the bound by the difference between the two counts. A sum of 32 means that replaying those 32 rows in the new order would save at least 32 calls. No replay is needed.

A check can move left many times. Once it moves right, the sweep has finished with that position. No check can move right more than one place. Even if the pattern changes completely, a future row can cost at most one extra predicate call compared with the original order.

## Costs and observed call counts

For each sampled block, the program initializes one counter per check, tracks the position of each sample call and makes 32 counter updates. With 12 checks, a sweep copies 12 references, compares 11 pairs and makes at most 11 swaps. The sweep runs only if a sampled row fails after the first check. Temporary storage grows linearly with the number of checks.

In the synthetic calendar example, the original scan made 24,599 calls on 4,096 rows. The adaptive scan made 11,291, including 1,548 sample calls. Both returned identical Boolean answers in input order, with 241 accepted slots. The eight sweeps made 81 swaps. For 4,096 points tested against a convex polygon, the original scan took 31,474 calls and the adaptive scan took 22,855.

Future savings depend on the workload. When the failing check switched from last to first after every sample, calls rose from 7,936 to 11,776 over 4,096 rows. In a separate 4,096-row case, moving a 100-cell check to the front cut calls from 50,176 to 7,936 while cell comparisons rose from 354,304 to 407,104.

## When to use it

Checks must be pure, deterministic and safe to run independently on every row. Outcomes can be correlated. Preserve the original order if the first error is observable or one check guards another. With cheap checks, the bookkeeping alone can outweigh the avoided calls.

For interleaved sources, `trial.py` tests a related strategy. It remembers the last failing check in one of 128 slots selected by source ID. If that check passes, it runs the ordinary scan. A hint must fail again to justify rejection, so collisions cannot change the answer. The programs filter routine log messages, clip tracked positions to a map region and compare worker demands with resource limits. An adverse case mixes many workers whose demands usually pass.
