# Parcel positions on a sorting carousel

A warehouse buffers parcels on a bidirectional carousel with 96 pockets.
A scan establishes a parcel's position. The carousel then presents other
pockets to the reader. Given the confirmed movements since the scan, find
the parcel's final position while it remains in its pocket.

Positions run from 0 to 95 relative to the fixed reader. Event byte 0
advances one position and byte 1 moves back one. Both moves wrap around.
For example, a parcel at position 95 receiving events 0, 0, 1 visits
positions 0, 1, 0 and finishes at 0. An empty history retains its start.

Each move permutes all positions. Applying the same history to two
different starting positions preserves their separation modulo 96.
Even an entire revolution leaves the initial distinction intact.

## Inputs and calculation

Each seed supplies 64 independent histories. A scan request chooses
uniformly among the 95 other pockets. The drive takes the shorter path,
moving forward for a tie. Each log covers a randomly chosen minimum
of 512 to 1,535 single steps and ends after the last move completes.

The specialist counts backward steps in the byte string. Subtracting
twice that count from the length gives the signed displacement. Add it
to the starting position and take the remainder modulo 96. This uses
one pass over each log and constant temporary space per history. It
also handles arbitrary movement sequences outside the sampling model.

The calculation assumes complete motion confirmations, a fixed ring
and a parcel that stays aboard. It cannot recover an intermediate scan
time or account for a parcel transferred to another pocket.

Run `python3 -B check.py` with Python 3.10 or later to compare against
chronological table replay for both seeds, every short sequence through
five steps from every position, empty inputs and long histories.
