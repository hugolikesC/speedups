# Removing decisions that cannot change under a batch of edits

Call `improved((operation, initial, edits))` with a tuple of records and
a tuple of replacements at fixed positions. The result contains the initial
score and every subsequent score in order, including unchanged scores.
The three operations are single-machine completion time, longest byte
line separated by LF, and greatest fall between ordered level readings.

## What can be proved before the first update

The entire batch is available. At each position, the initial record and
all its replacements bound every value the position can ever take. Pass
these bounds through the ordered calculation. If every possible input
to a branch gives the same decision, remove that branch from the update
problem. Some records then contribute only an additive amount. Others
cut the dependency on earlier state completely.

For example, a machine always reaches a job between minutes 40 and 65.
If all versions of its release are at or before 40, only its duration
can affect completion. If they are at or after 65, the job always starts
at its release and the arrival time can be forgotten. Intermediate
releases keep their full conditional rule.

This is interval analysis applied to a finite edit batch, followed by
partial evaluation. Combining extrema that occur at different times
can make the bounds loose. It is safe because every actual version is
inside the bounds. Replacements are still replayed in their given order.
Extending a batch with previously unknown values requires new bounds.

## Collapse untouched runs

For sparse edit positions, keep each editable record and replace the
fixed runs between them with equivalent records. Translate edit indices
once. With m editable positions there are at most m + 1 frozen runs.

* A schedule with work W and finish F from zero maps time t to
  max(t + W, F). This holds for one job and is preserved by composition.
  A single virtual job with release F − W and duration W has that map.
* Byte fragments can be joined exactly, with no separator inserted.
* A run of readings with minimum L, maximum H and greatest fall D can be
  replaced by the three readings L, H, H − D. The last lies in [L, H].
  The new run has the same extrema and internal fall. Every crossing fall
  uses only the left maximum and right minimum, so any exterior context
  gives the same answer.

The virtual job is the same representation used by the competing
three-level schedule. Here the run boundaries come from the edit set.
The implementation requires at least a threefold reduction even under
the bound of 4m + 3 records. In the sparse checks, seven edited positions
in 401 records leave four frozen runs, giving 11 schedule or text records
and 19 readings. Joining fixed text still copies bytes.

## Specializing the remaining decisions

**Schedules.** Bound incoming time by propagating the smallest releases
and durations together and the largest together. The update
max(time, release) + duration is monotone in all arguments. A compulsory
start at release discards the earlier schedule. A job that cannot wait
adds its duration to the preceding group. Keep an ordered reduction tree
of the remaining groups. Factor the last group's work out of the tree
because it adds directly to every finish. An edit there that leaves the
group release unchanged requires no tree repair. Up to 48 jobs, use two
halves and rescan only the changed half.

**Level readings.** Start a section whenever the lowest possible reading
is at least every preceding upper bound. For any later trough, that
reading does at least as well as any earlier peak. The overall fall is
therefore the maximum of the internal section falls. The largest earlier
lower bound minus the current upper bound gives a guaranteed fall, with
zero as the minimum. The largest earlier upper bound minus the current
lower bound gives a possible upper limit. Maximize the first over the
sequence and the second within each section. A section that cannot beat
the guaranteed score needs no maintenance. Short surviving sections use
a direct scan, longer ones an ordered tree. A second maximum tree avoids
scanning a large collection of section scores.

**Byte lines.** Reserve a site at every fragment that can contain LF in
any version. All intervening fragments contribute just their total byte
length. A site stores its maximum, leading and trailing widths and whether
it lacks LF. For up to 64 sites, map each intervening gap to its current
line. Changes in a gap adjust that line by a length difference. A changed
site rebuilds the map from the summaries, including the possibility that
several gaps now belong to one line. A site's isolated maximum is safe
to include because joining exterior pieces can only extend its first
and last lines. For more sites use a tree over gaps paired with their
following sites. The only new crossing width is left suffix plus right
prefix. Multiple LFs inside one fragment still occupy just one site.

These trees use the original ordered reduction and stop at equality of
the entire summary. The line map shares the rival's idea of updating a
line by a length difference. The rival tracks each current LF separately
and propagates tank peaks until they agree. Here the positions of all
possible breaks and the permanent peak boundaries are fixed for the batch.

## Work and limits

The all-work check starts with 256 jobs released at zero with unit
duration and changes the first 96 durations to two, one at a time. The
eight-record tree rescans 768 records and performs 480 parent joins
after construction. The three-level schedule visits six jobs, six
virtual jobs and eight bands per edit, or 1,920 visits. The new schedule
checks the edit set, extracts releases and durations, copies four arrays,
processes 96 bound updates and classifies 256 positions. It retains one
group. All 96 updates adjust the final work with zero parent joins.
Similarly, in the bounded-rises check the 140 readings and their edits
prove every fall is zero. Producing all 141 scores is still required.
These are counts for particular inputs, with different costs per unit.

With n records, q edits and m distinct edited positions, the maintained
sequence has O(m + 1) records after the sparse test whenever q is positive.
Sorting positions and possible sites costs O(m log(m + 2)). Total work
is O(n + q log(m + 2)) with ordinary dictionary costs and constant-cost
integer operations. Add the input byte volume for text, including the
replacement bytes. Large schedule integers also have arithmetic costs.
Temporary slices and the complete output can use O(n + q) extra slots,
plus byte buffers. Setup can outweigh any savings for few edits. Large
contradictory edits can leave all guards unresolved. The reading tree
then uses individual leaves and can do more work than a blocked tree.
When breaks change frequently, rebuilding even a small line map may
cost more than repairing a few widths. The fixed cutoffs are heuristics.

A further use is a capped inventory ledger. Bound stock before each
delivery or withdrawal. Guaranteed saturation erases earlier dependence
for the final balance, and runs that provably never hit either limit
can be combined by summing their signed changes. The monotone transition
and the sufficient summary must be established for each new application.

Run `python3 -B check.py trial.py competitor.py` with the reviewed modules
as arguments. The checks compare all five methods to an independent
oracle, including exact types, retained answers, extreme values, changing
breaks, dense edits, sparse repeated edits and both development seeds.
