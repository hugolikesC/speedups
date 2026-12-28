# Revising histories of position swaps

These applications use the **BV** `sprite` operation. A byte identifies a
position. Each instruction exchanges two positions for every item. Return
the complete destination list in input order for the initial program and
again after every replacement, including unchanged instructions.

## Applications

**Race review.** The starting grid assigns each of 24 entries a distinct
rank. A pass exchanges neighboring ranks. Each of 12 laps has 24 to 40
passes, concentrated toward the middle of the field. Officials review the
laps in order and revise one or two records per lap. A correction shifts
the reported location of a pass by one rank. Later passes still name
positions, so the entries involved in them can change. Each answer gives
every entry's finishing rank.

**Parcel dispatch.** A manifest lists the original dock for 4,096 parcels
arriving in consignments of up to 16. A plan exchanges the destinations
of pairs of docks among 12 available docks. Eight revisions can affect
any of its 14 exchanges. The output must preserve repeated destinations
and parcel order. This case has little composition work to amortize an
index and requires a long output on each changed version.

These distributions exercise adjacent exchanges with corrections clustered
by lap, then arbitrary exchanges with many repeated input labels. Neither
application requires an image or a full set of occupied positions.

## Specialist

The specialist handles any valid swap history under this operation. It
decodes the program locally. Starting from the identity, it visits the
exchanges backward and swaps two table entries per step to build the map
from initial to final positions.

A cursor tracks the inverse of the prefix strictly before the next edited
instruction. This gives the original label occupying each position there.
Moving the cursor across a step swaps two entries of the inverse. The
same rule works backward because an exchange undoes itself.

For each replacement, look up the two original labels occupying the old
pair of positions. Exchanging their final destinations cancels the old
step while preserving the effect of every later step. Repeat with the
new pair to install the replacement. The prefix excludes both steps, so
the same inverse serves both lookups. The new map translates the original
input bytes before the next edit is read.

Setup uses one pass to decode and one to construct the map. Each changed
instruction costs two destination exchanges, a pass over the source bytes
and work proportional to the distance from the previous changed index.
The first move starts at zero. The implementation copies references for
the crossed steps. It retains the decoded program, two 256-entry tables
and the requested snapshots. Alternating between distant positions can
require nearly a full traversal on every edit. Operations that merge
positions violate the inverse requirement.

Run `python3 -B check.py PATH_TO_TRIAL_PY` on Python 3.10 or later. The
checks compare all snapshots against a fresh forward simulation of slot
occupants after every change.
