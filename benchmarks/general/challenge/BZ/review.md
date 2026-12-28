# When the edit already identifies the affected rows

Recording the cells read by a pure query can transfer to other live views
with data-dependent branches. It requires complete visibility into reads
and a stable query definition. The main challenge here is that the input
layout often identifies the candidate rows directly.

* For an order, keep a dictionary of line subtotals per discount band.
  A quantity, price or band edit repairs one entry. Keeping only the last
  write per cell visits each repriced group at most once per batch and
  avoids multiplying quantities by prices again for discount edits.
* For a layer edit, the cell index modulo the pixel count identifies the
  sole candidate. Even a hidden foreground or background edit updates
  the stored source for subsequent opacity changes.
* For a shuttle, a changed link can affect only its own sign and two
  predecessor levels. The path to the first changed link is unchanged,
  so the final graph suffices. Swapping targets in a permutation gives
  at most six candidate positions. General edits use predecessor sets.

These rules avoid tracking each read and extracting bits from subscriber
masks. They require application knowledge that a generic tracker may lack.
Both approaches still materialize complete ordered frames. Dense repricing
leaves little computation to skip, and repeated edits within a batch can
cause redundant candidate updates in the specialist.

Run `python3 -B check.py /path/to/trial.py` on the reviewed module to
compare complete answers and exact types. No elapsed-time conclusion
follows from the checks.
