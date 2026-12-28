# Finite columns for binary edit replay

The method transfers to fixed Boolean networks with a known batch boundary.
For example, an editor can replay a recorded series of layer-visibility
changes through nested groups. It must preserve every intermediate
observation. Interactive edits that depend on earlier replies rule out
packing future edits into the current calculation.

The challenger chooses the narrower representation from the payload alone.
For K edits and N controls, if 8 × 2^N ≤ K, it evaluates all assignments
once, using one byte per assignment. The current flags form the lookup
index. The small audio case needs eight bytes per output and direct byte
indexing for all 240 observations. Otherwise, each maximal on-interval
from s through e exclusive contributes 2^e − 2^s to a finite column.
One bit per edit suffices. Store the old bit before changing the interval,
then extract the observed bit at that edit's position. The final lane
supplies every final value. An empty replay uses one initial lane.

The main failure mode is **too little work per actual change**. A scalar
implementation can keep the previous outputs across repeated settings.
Packing still charges for encoding and decoding the queue. For very long
histories, integer updates and per-observation shifts can also copy many
limbs. Both packed approaches share this risk. The assignment table avoids
those shifts at the cost of exponential width, so its size test precedes
allocation. A width comparison alone cannot predict elapsed time.

Run `python3 -B check.py /path/to/trial.py` on Python 3.10 or later.
