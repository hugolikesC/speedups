# Threshold decisions after edits

**The opportunity is repeated writes to the same records.** A row version
overwritten before a decision needs it can disappear without ever being
scored. This transfers to document layout, deadline feasibility and trace
classification when row scores are independent, bounded and pure.

The competitor keeps one dictionary of unresolved records. Bulk updates
retain the last write per index. Replacing an existing key preserves its
position, so only newly appended keys need their old contributions removed
from the settled sum. Each page contributes one guaranteed line plus zero
to seven wraps. Other rows contribute zero or one. The settled sum and
the number of unresolved slots bound the answer.

If the bounds straddle the threshold, the competitor scores the unresolved
records together and saves an exact snapshot. For a large binary refresh
with every slot unresolved, it instead looks for enough successes or
failures to settle the answer. No future frame is inspected. Space is
linear in rows and replies. Each edit enters the dictionary once, and
each ordinary snapshot charges its scoring work to initial or edited
records. A large refresh can pay for at most one additional scan.

**A long edit batch can touch very few slots.** In the repeated-write
test, all 80 crews meet their deadlines. An initial threshold of 80 is
followed by 40 batches of 80 replacements of the same crew, again with
threshold 80. The submitted queue discards its cache each time, requiring
3,280 row scores. The competitor needs 120. Both process all 3,200 writes.
An eager incremental control that coalesces each batch can also match
120 scores on this example.

The opposite case is a single threshold of one with the first crew
already qualifying. The queue stops after one score and the competitor
commits all 80. When thresholds repeatedly force exact totals, dictionary
maintenance can also lose to eager updates. Counts alone do not establish
elapsed-time improvements.

Run `python3 -B check.py /path/to/trial.py` with the reviewed module to
check full ordered Boolean tuples against independent recomputation.
