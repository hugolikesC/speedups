# Two cached centers for ordered range queries

The submitted method fits repeated range queries that share an interior
boundary. It applies to clipped stock changes, maximum excursions and
ordered route costs because each contiguous range has an exact summary
that can be combined in order. The main risk is loss of locality. Even
two frequently revisited regions can force a complete rebuild on every
query when only one center survives.

The challenger keeps two midpoint indexes and uses the most recent
eligible center. Each array is indexed by the actual query boundaries.
A correction moves the limits of the valid entries in both arrays.
Discarded entries can remain allocated until overwritten or released at
the end of the call. Short ranges of at most eight items use direct scans.
Longer ranges grow from raw values using directional recurrences. For
example, prepending a reading extends the greatest prefix or resets it
to zero, and the only new candidate for the greatest suffix is the new
total. Queries never inspect later events.

One check alternates the first and second halves of 128 stations for
24 queries with no edits. By construction the single center needs 63
route products per query, or 1,512 in all. Two centers need 62 products
to build each pair of halves around a midpoint and one final product
per query, or 148 in all. These counts exclude storage and dispatch.
Three disjoint regions in rotation defeat both policies. Frequent edits
near a center can also favor a segment tree. Two arrays can retain up
to twice the source length plus two entries even for narrow queries.

Run `python3 -B check.py /path/to/trial.py` to compare all four methods
with simple independent scans, including the alternating examples.
