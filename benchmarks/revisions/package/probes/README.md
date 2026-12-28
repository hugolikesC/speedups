# Lift counts for a loom sampler

A textile designer compares drafts for a sampler woven in four panels.
Each byte describes one pick, or pass of the weft. Bit j is set when
shaft j is raised. The report distinguishes the number of picks spent
raised from the number of times each shaft begins a raised run. Holding
a shaft up for several picks counts as one lift.

## Summary and concatenation

The answer contains the pick count, first and last masks, eight counts of
raised picks and eight counts of lifts. Both count tuples start at the
least significant bit. All shafts start lowered. For an empty draft the
masks are both `None` and every count is zero. Every byte is a valid mask,
so a truncated draft needs no special decoding.

The scanner translates each bit into a stream of zeros and ones. Each
initial one and each zero followed by a one starts a lift. For example,
masks 3, 1, 0, 1 raise shaft zero on three picks in two runs. Shaft one
is raised once.

At a join, add the two sets of counts and keep the outer masks. For each
bit set on both sides of the seam, subtract one lift because the two
runs are continuous. This accounts for the only adjacency added by
concatenation. It gives the same summary under every grouping, with the
empty summary as identity. Panel boundaries do not reset the shafts.
The reference independently counts whole masks and newly raised bits.

## Revision pattern

Each of 56 drafts contains four equal panels made of 256-pick swatches.
The last three panels begin with the same alternating plain weave for
comparison. These control swatches start at exactly one quarter, one half
and three quarters of the draft. Other swatches carry diagonal bands with
varying slopes, positions, widths and directions. An edge shaft alternates
on successive picks and switches phase between drafts. Its bit therefore
changes at every position outside the controls on equal-length updates.

All panels grow once, after draft 28. The controls move with them.
The checks compare individual bytes on every transition. This is a
deliberate stress case for sampling a few aligned blocks to estimate
how much of a revision survived. The three controls agree on 54 of 55
transitions even though all other positions change on those transitions.

A full scan uses one translation and two counts per shaft, with linear
temporary storage. Merging two summaries costs fixed work for eight
shafts. The report measures the draft alone and does not model mechanical
wear or fabric quality.

Run `python3 -B check.py path/to/validate.py` with Python 3.10 or later.
