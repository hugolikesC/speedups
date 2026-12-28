# Tracking parcels on paired sorting belts

A controller records movements on two independently driven recirculating
belts. A parcel was last seen at a known position. Replay the movements
since that observation to recover its belt and position. Each history is
independent. The result is a tuple of final states in input order.

Each belt has 64 numbered positions. States 0 through 63 refer to belt A.
Add 64 to the position for belt B. Moving forward wraps from 63 to 0 and
moving backward wraps from 0 to 63.

| Event | Controller action |
|---|---|
| 0, 1 | Advance A or B respectively by one position |
| 2, 3 | Reverse A or B respectively by one position |
| 4 | Transfer the parcel at position 0 on A to position 0 on B |
| 5 | Transfer the parcel at position 32 on B to position 32 on A |

Each transfer affects only a parcel at the stated source. The controller
has already checked destination clearance. The log records completed
movements. No slips, missing events or removals are modeled. For example,
a parcel starting at 63 follows events 0, 4, 1 through states 0, 64, 65.

Each synthetic job has 64 histories. Three to five steady runs alternate
with short bursts of three to ten individual commands. A run repeats a
drive cycle 88 to 144 times, with the belts moving at equal rates or one
making two advances per advance of the other.

The specialist searches for the next transfer off the current belt.
Until then, actions on the other belt cannot move the tracked parcel.
Forward and reverse steps on its belt combine into one displacement
modulo 64. Two byte counts give that displacement. At the transfer event,
the supplied table decides whether the parcel switches belts. The search
then resumes on the resulting belt.

This uses linear work and constant scratch space per history. Searches and
counts can read a segment three times. Frequent transfer commands can make
short segments expensive. The rule requires these specific movements and
transfer points. It does not assume a particular cycle or event distribution.

Run `python3 -B check.py` to check both seeds against chronological replay,
all initial states with up to three commands, empty inputs, long runs,
transfer boundaries and saved answers.
