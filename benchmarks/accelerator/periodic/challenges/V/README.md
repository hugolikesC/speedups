# Rotations must read the previous state

Every row reads the same starting values for its tick. Writing each
destination immediately can erase a source needed later. A swap then
duplicates one value, and a complete turn can lose the original sequence.

These cases include signed offsets, overlapping swaps, two destinations
sharing a source and a running meter that needs the old rotating fields.
One rotation mixes both inputs in each row. The longest schedule stops
one swap short of a full sweep.

The checks compare hand answers with a simultaneous simulator. Every
case also distinguishes that result from both forward and backward
sequential writes.
