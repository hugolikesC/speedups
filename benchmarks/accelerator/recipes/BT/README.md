# Choosing render strips for a review

An animation studio has a queue of foreground matte and shadow passes
split into strips of frames. Each refresh previews the next jobs for
the available render slots. A preview does not consume a job. The same
strip can appear again with a different revision.

## Inputs and decisions

The setup gives the number of slots, minutes remaining to each sequence
review, shot records and a fixed queue in submission order. A shot record
contains its sequence ID, the requested cut and the latest revisions
delivered by layout, motion and lighting. A delivery covers revisions up
to and including its number. A job contains its shot ID, layer (0 for
matte or 1 for shadow), first frame and exclusive stop frame.

Each refresh supplies review replacements as pairs of sequence ID and
minutes, and revision replacements as triples of shot ID, column and
revision. Columns 1 through 4 select the requested cut, layout, motion
and lighting in that order. All changes apply together. IDs are zero
based, edits name each field at most once, and the slot count is between
one and the queue length. Graph inputs are nonnegative signed 64-bit
integers with positive requested cuts.

A matte needs both layout and motion at the requested revision. A shadow
also needs lighting. Ready jobs score 3 for a review in 30 minutes or
less, 2 for up to 90 minutes and 1 otherwise. Earlier submissions win ties.
Blocked jobs score zero and are omitted even when slots remain. Each ticket
reports the queue ID, shot ID, requested cut, layer, first frame, stop
frame and priority.

## How the two operations fit

The graph shares a review band across a sequence and the earlier of the
two delivered layout and motion revisions across both passes of a shot.
A new layout revision can leave the matte blocked while motion catches
up. Only a change in a pass score needs to reach the ranking. A list of
queue IDs per pass lets the program replace every affected strip score
exactly once. The first ranking uses the first edited graph result.
Current cut numbers come directly from graph outputs, so even unchanged
winning IDs and scores can produce revised tickets.

The ordinary Python path recalculates pass priorities, projects them
onto the queue and searches the three priority bands in order. Up to
256 passes fit a byte translation table. Larger projects use indexed
selection. Both approaches keep the complete tie order.

Each stream has 26 previews. Local edits move the next review and update
one shot in stages. Turnover reschedules all reviews and publishes many
shots together. Graph construction, reading the complete pass vector,
expanding a change across many strips and rebuilding a heavily changed
ranking can dominate a short run. The example checks readiness and
priority only. It does not model execution or render duration.
