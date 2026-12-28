# Editable snapshot programs

The transferable idea is to keep the part of a dependency analysis that
an edit cannot change. This works for pure stages with explicit reads,
simultaneous writes and immutable values. Overwrites and independent
resets can remove long stretches of work.

The challenger keeps one backward demand record per visited stage.
A splice leaves the records for every stage strictly after the removed
interval intact, even when that suffix still needs earlier values. It
extends the analysis only from the cut. An unchanged suffix that reads
nothing earlier also preserves its answer when positions are equivalent.
Inventory positions repeat every seven stages. Draft numbering requires
the actual position.

Replay uses job-local memoization of blends, stock transitions and
reindentation by their effective arguments. The memo clears after a
version if it exceeds 1,024 entries. A single selected write can read the
current state directly. Multiple writes share a snapshot.

**The strongest challenge is dense dependency propagation.** A full
permutation of pose parents keeps every slot live. The challenger restores
the prefix before the edit and runs an inline composition loop with no
dependency scan. For other kinds, an edit near the end can discard almost
the whole backward analysis. In that case a prefix cache may also win,
especially when hashing inputs costs as much as recalculating values.

Run `python3 -B check.py PATH_TO_TRIAL` with Python 3.10 or later. It
compares every ordered answer and its recursive types, including edited
histories with repeated writers, position shifts and empty programs.
