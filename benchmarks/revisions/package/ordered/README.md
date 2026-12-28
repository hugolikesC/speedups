# Dry spells in a daily rainfall ledger

An archive editor tracks the earliest longest dry spell while correcting
daily gauge observations. Each synthetic ledger has one row per day in
chronological order. Rows give a gauge code, day number, rainfall in
millimetres, source and a final status. The status is authoritative.

## Exact summary

Recognize a tab, one of the letters D, W or M, and a line feed. D marks a
dry day. W marks a wet day and M a missing reading. Both end a dry spell.
Ignore all other bytes, including unfinished rows, invalid status fields
and carriage returns between a flag and its line feed. An ignored row
contributes no day. Use M to represent a gap that should break a spell.

The result holds the first two bytes, the last two bytes and an ordered
tuple of eight integers. Short inputs retain all available bytes at each end.

1. Number of recognized observations
2. Wet count
3. Missing count
4. Number of separate dry spells
5. Leading dry length
6. Trailing dry length
7. Longest dry length
8. Earliest zero-based observation index of a longest spell, or −1 if none

For example, the flags D D M D D produce (5, 0, 1, 2, 2, 2, 2, 0).
Positions count observations, independent of byte offsets or dates.

## Scan and merge

The scanner extracts flags with a fixed byte pattern and splits the flag
stream at wet and missing observations. The independent reference reads
complete lines and updates a running dry count.

A three-byte marker can cross a cut in two ways. The retained bytes cover
both, and at most one marker can span a given cut. Merge inserts any such
observation between the two summaries. A nonempty dry suffix and dry prefix
form one spell, so the count drops by one. Compare the left maximum, the
joined spell and the right maximum in that order, changing the winner only
for a longer spell. Offset right-hand positions by the left observation
count. This reconstructs the same ordered summary at every split, giving
associativity even inside a marker.

A scan reads the entire input and uses temporary space proportional to
the number of observations. A merge uses bounded byte fragments and a
constant number of integer operations. The summary cannot validate dates,
deduplicate days or infer gaps from missing rows.

## Revisions and replay

Each seed supplies 56 full snapshots. Each of two sites starts with an
archive, then gets nine consecutive backfills, six new rows in two writes
each and six scattered correction batches. Switching sites replaces the
whole document. Partial writes stop before the final status or line feed.

Run `python3 -B check.py /path/to/validate.py` with Python 3.10 or later.
The check runs the supplied validator on seeds 1 and 2, compares every
reply to the line-based reference and tests both merge orders on small
inputs at every pair of cuts.
