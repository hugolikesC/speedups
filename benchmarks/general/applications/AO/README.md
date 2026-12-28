# Photo library star rating polls

A gallery displays a shortlist of the highest-rated photos in its library.
Each position in the import order is a stable photo ID. The display ranks
by decreasing stars and uses the smaller ID first on a tie. Zero means
unrated. The gallery still fills all k slots when many photos are unrated.

## Input and polling model

`cases(seed)` returns one job containing the initial ratings, k and the
ordered update batches. The synthetic library has 2,800 to 3,800 entries
and a shortlist of four to seven rows of six thumbnails. Most photos start
unrated. The remaining ratings range from one through five stars.

A viewer visits ten contact sheets. While each is open, the metadata
reader polls the 48 visible entries five times. One poll includes a
rating edit and other polls can include additional edits. Selecting the
same rating again clears it. A navigation poll returns no entries.
The resulting 60 polls report 2,400 replacements, many identical to
the last known values. No photos or personal metadata are needed.

## Manual implementation

`special(initial, k)` builds a private score column and an initial ordered
answer. Each `apply(batch)` takes distinct ID and replacement pairs
and returns an immutable tuple of k IDs after the entire batch.

An empty poll leaves the result unchanged. Repeating the last nonempty
batch also has no effect because each assignment replaces a value.
Other batches store all changes. The method checks both the old and new
rank of each changed ID against the previous kth score and ID. If all
are strictly below that boundary, the same IDs still lead in the same
order. A later demotion can still expose a previously unseen edit.

For ratings from zero to five and k at most one quarter of the library,
the column is a byte array. Search each rating from five down, finding
IDs in increasing order until k have been collected. This takes at most
six passes over the column and avoids maintaining a separate index.
Larger selections use a stable full sort. Any initial score or later
replacement outside the star scale selects the integer-list and sort
implementation for the rest of the session.

Storage is linear in library size, including the last nonempty batch.
An empty poll costs constant work. Comparing or applying a batch can
take linear work in its length. A refresh costs O(n + k) on the packed
path or O(n log n) with sorting. A change involving a leader can trigger
a refresh even if the final displayed order happens to be identical.

## Checks

Run `python3 -B check.py` with Python 3.10 or newer. It compares every
reply with a stable full sort, interleaves two independent instances,
and verifies saved answers after disposal. Cases include both seeds,
cutoff ties, full replacements, empty polls and signed score extremes.
