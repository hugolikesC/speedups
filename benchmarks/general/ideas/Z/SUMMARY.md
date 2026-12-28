# Sharing event log scans across historical reads

A warehouse audit asks how many units were in several bins when each order shipped. The log records physical counts and adjustments. A physical count gives a complete starting value for that bin. Once we find it, we can skip earlier adjustments for every requested observation until the next count of that bin.

Suppose the first four rows set bin 7 to 12 units, remove 3 from it, update bin 8 and set bin 7 to 20. Reading bin 7 after rows 4, 2, 3 and 2 must return 20, 9, 9 and 9 in that order. The last three answers share one subtraction. Keeping only the final count would lose all three.

## Finding the intervals to replay

The method in `experiment.py` works on a frozen log with random access. Each read names an integer slot and a cut, the number of rows already applied. A cut of zero returns the common initial value. The caller supplies a batch of queued reads and can wait for the batch before receiving its first reply.

Updates must always return an immutable value determined solely by the previous slot value and the update argument. Only reply values and order may be observable. Reusing a slot requires an explicit assignment. Changes that consult another slot can invalidate a skipped interval.

For one read, search backward for the latest assignment and replay subsequent changes. For a batch, first check whether each positive cut immediately follows an assignment to its slot. If so, return those values directly. At the first miss, discard the tentative replies and sort the requests by cut, keeping their original positions.

Walk backward from the latest cut. At each cut, register its reads before examining the preceding row. For every pending slot, remember its last requested position in chronological order. Finding an assignment fixes the start of that interval and its initial value. Earlier rows cannot affect the interval because the assignment replaces the entire state. When no reads are pending, jump to the next cut.

Replay the intervals forward together. Advance through overlapping portions once, applying each row only to its active slot. Skip gaps, save each immutable answer at its original position and retire the slot after its last read in that interval. Stable sorting keeps duplicate reads in order.

## Costs and limits

A batch of B ≥ 2 reads with latest cut M needs at most B initial probes. The reverse pass visits at most one eighth of M rows, rounded down. When that budget runs out, keep the intervals already found and replay unresolved reads from the beginning. The forward pass visits at most M rows.

No persistent index needs a warm-up. After a failed probe, each batch pays for sorting, dictionary lookups, interval creation and retirement. Sorting costs O(B log B). At most B intervals and one active state per requested slot are needed. Budget separately for state contents and saved replies. Smaller batches can revisit the same rows.

## What the demonstration counted

The demonstration compared all 32 replies per batch on 8,192 rows covering 7,172 slots. For reads across four separated periods, independent replay visited 3,200 rows and called the update function 48 times. Shared replay visited 541 rows and made 32 calls. The 541 visits include one probe, 272 backward visits and 268 forward visits. Planning and replay also required 604 dictionary operations.

With no assignments, a single forward sweep visited 7,940 rows. Shared replay visited 8,933 rows. Both methods made 996 update calls. These counts illustrate the cost of searching when the log has no useful restart points.

## Other applications

The programs in `trial.py` reconstruct painted tiles at undo positions, audit garage occupancy and refused arrivals, and recover recent command menus across workspace changes. They buffer changes during the backward walk. The adverse case sends dense command streams through two slots without a workspace change, testing the cost of restarting with a forward sweep.
