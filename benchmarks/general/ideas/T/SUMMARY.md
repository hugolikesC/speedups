# Reusing failed checks when filters change

A catalog item must be in stock, fit the budget and ship to the selected region. If the price rules it out, changing the region cannot make it eligible. The filter can skip that item. Now raise the budget. The item might still be ineligible because the new region is outside its shipping area. The new budget makes the skipped shipping check relevant again.

## Keeping one reason for rejection

A row qualifies only if it passes every check. Rows and check definitions stay fixed. Each edit replaces one immutable input value. Checks must return a Boolean for every valid input, have no observable side effects and depend only on the row and declared inputs. Each check must declare every input it may read, including conditional reads. Extra dependencies cause extra work. Missing one can leave a stale answer.

Build an index from inputs to checks. Stop testing a row at the first failure and put the row ID in that check's bucket. Rows that pass every check share a separate bucket. On an edit, detach the affected buckets and the passing rows before moving any IDs. This keeps a row from being processed twice. All other rows still have a valid reason for rejection.

A passing row needs only the affected checks. If it now fails, mark it with a token for the current run of edits to that input. While the token matches, its other checks are still known to pass. Switching to another relevant input replaces the token. When an edit invalidates a rejection and the row has no matching token, the filter must consider every check. A second failure could have gone unnoticed.

Failures can be correlated. For each group of rejected rows, start with the check that rejected them. When a different check fails, try it first on the next row in that group. If the guess passes, continue in declaration order without repeating it. Two consecutive wrong guesses on rejected rows disable prediction for the rest of that bucket. A prediction alone never rejects a row.

The filter returns an immutable byte string in original row order, one byte per row. It copies the whole string when any result changes. The method cannot preserve a first-error report or a trace of which checks ran.

## What the work counts show

The synthetic workload in `experiment.py` applies 96 checks to 768 rows. Each row accepts one setting of a local control. Other settings change which check rejects it. A local edit affects eight checks. Initialization took 41,808 predicate calls for both the bucket method and a direct scan that stops at the first failure. Over 48 edits, the bucket method made 7,296 row visits out of a possible 36,864. Including initialization, it made 134,784 calls against 2,048,592 for direct evaluation and 368,640 for a table that caches every check result.

The local edits also required inspecting 432 bucket slots, appending 7,296 row IDs and copying 36,864 output bytes. Storage grows with the rows, checks, inputs and declared dependencies. If the checks are cheap, maintaining these lists can cost more than the work avoided.

A second workload changed a shared input 16 times. Every row needed another visit. On those edits, prediction used 304,320 calls against 668,928 with the same buckets and a fixed check order. The advantage depends on correlated failures. In a case with just two rows per bucket, one edit made all 192 rows fail the first check. Prediction took 287 calls against 192 for direct evaluation.

## Applying the method

The programs in `trial.py` test production schedules against machine downtime, filter log lines by excluded phrases and find depots within every customer's delivery radius. Each edit changes one rule. During repeated edits to that rule the filter can focus on rows that pass all the others. The adverse case moves delivery boundaries around a cluster of depots where most remain eligible. When at least six of the first eight rows qualify, the implementation switches to caching whole columns of results.
