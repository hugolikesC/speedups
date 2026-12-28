# Color checkpoints for a print run

These workloads use the `trail` operation of target CL. A press records
two signed color deviations from a reference patch, in hundredths of a
unit. A job profile supplies a tolerance. The report keeps samples where
the color has moved far enough from the last reported sample to warrant
a new checkpoint. This synthetic rule uses Euclidean distance in two
coordinates and ignores lightness. Its scope is checkpoint selection.
Print quality assessment would require a separate calibration.

Each payload contains the operation, the ordered tuple of readings and
the tuple of squared tolerances. Keep the first and last readings when
present, returning a singleton just once. Keep an interior reading only
when its squared distance from the last retained reading strictly exceeds
the squared tolerance. Each answer contains the retained indices in order.
Return answers in query order, including duplicates.

* The **ordinary** run has five periods of drift and instrument noise.
  An ink adjustment starts each period of 15–22 readings near the reference.
  The 48 jobs draw from twelve tolerance settings in tenths of a unit.
  Readings can reverse direction and revisit earlier colors.
* The **adverse** calibration strip varies both ink channels across 96
  swatches. One channel changes direction every 24 samples. The 48
  candidates cover separate narrow bands of tolerance. With many distinct
  decisions, the program may repeatedly split groups and copy prefixes.

## Specialist

`special` sorts unique limits and scans once while their decisions agree.
Every pending group shares a retained prefix, so the next squared distance
is the same for the entire group. If the distance exceeds the smallest
limit but stays at or below the largest, binary search separates limits below the
distance from those at or above it. The latter group resumes at the next
sample with the old prefix. The former appends the current index and
continues with the new reference color. Completed groups share an immutable
answer. All queries must be available together.

For N readings, Q requests, U distinct limits and T distinct traces, there
are T minus one splits for a nonempty batch. Expected work is bounded by
O(Q + U log(U + 1) + NT), including sorting and copying. Space including
answers is O(Q + NT). Early splits can leave nearly independent scans.
A later return to the same reference color does not merge the branches.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later.
It compares all four methods with a separate deletion-based reference,
including exact threshold ties, repeated coordinates and reversed queries.
