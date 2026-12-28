# Reusing an ordered batch on its first job

A single frame goes straight to evaluation. For a longer job, compare the
first and last frames. If they match, verify that every frame equals the
first, including its replacements. Assigning the same absolute values
again leaves every field unchanged. One immutable reply therefore serves
the whole job. Equality includes order and duplicates.

Otherwise, compare each batch with its predecessor. An identical batch
with no changes can use the preceding reply. Plain jobs with at least
three frames can also revisit an older batch, so they keep a dictionary
from ordered item tuples to replies until the job ends.

## Handling field changes

Usually a watched batch reads directly from the current state. Reuse then
requires every replacement to equal the value already in that field.
There is one exception. Before computing a batch, look one frame ahead.
If it repeats the items and writes some but fewer than all fields, collect
the values read during the current computation in a small dictionary.
Each first lookup copies the value from the state. Each score call gets
its own temporary lookup method.

On a repeat, compare replacements against recorded values. Ignore a write
to an unread field for this comparison, but still apply it to the state.
If all recorded values agree, each pure score starts with the same item
and sees the same sequence of answers. Each branch and subsequent read
therefore stays the same. This argument also covers repeated reads, no
reads and multiple consecutive hits. Any changed recorded value triggers
fresh evaluation of the whole batch.

For example, a route selector might consult only the left lane's rate
when a switch points left. A new right rate leaves that reply valid. A
later switch to the right changes a recorded field and forces a fresh
calculation using the new right rate.

## Ordering and cost

A uniform batch needs one value for a full reply. Its ranking follows
position order without calling either function. Otherwise each fresh
batch evaluates every position. The first maximum wins for one place.
For more places, a stable descending sort preserves increasing positions
on ties. A full reply preserves every value in input order.

Setup builds the watched state once. Equality can inspect a whole batch,
and the initial check can scan the whole input. For n items, a fresh
ranking costs up to O(n log n) comparisons and O(n) temporary space.
Full replies and one-place selection take linear work apart from callbacks.
Watched reuse checks at most the current edits after comparing items.
Observation stores at most one entry per distinct field read. Plain lookup
hashes a tuple in linear work and stores references for each distinct
batch. These costs assume ordinary dictionary behavior and fixed integer
widths. Large integers increase hashing and comparison costs.

Fresh plain batches can pay for hashing without a hit. Changing one
widely read field on every repeat can waste the recording work. If
the next frame has no edits, observation is skipped, so an irrelevant
edit two frames later may cause unnecessary recomputation. A reordered
watched batch also starts over. These checks can outweigh cheap scores.

Run `python3 -B -bb check.py` for differential tests against independent
per-position evaluation and a full sort with explicit position ties.
