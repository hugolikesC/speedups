# Grayscale palette reduction with AQ

A diagram exporter needs the fewest gray tones that keep every original
shade within a requested absolute error. The shades are sorted, distinct
12-bit integer codes. A replacement tone may be any integer code. Each
group contains consecutive shades. The objective ignores shade frequencies
and measures numeric error, with no perceptual weighting.

## Encoding and output

This uses the AQ `route` operation. Vertex i marks a cut after i shades.
An edge from i to j represents replacing shades i through j−1 by one tone.
Its fee is half the difference between the extreme codes, rounded up. An
integer midpoint attains that error. No smaller maximum error can cover
both extremes. The complete graph of forward edges is the input shared by
all methods. Its construction from the palette is outside the query job.

A minimum-hop path gives the fewest groups. Edges appear in descending
destination order, so ties favor a longer first group, then a longer second
group and so on. Each answer contains every cut, including zero and the
final count. For shades 0, 2 and 4 at tolerance 1, either adjacent pair
can share a tone. The selected path is `(0, 2, 3)`. At tolerance 2 the
path is `(0, 3)`.

## Traffic

* **Ordinary** uses black, white and four families of related diagram
  shades. The preview slider moves toward a coarser palette, reverses
  direction and makes a final adjustment.
* **Adverse** uses a nearly uniform reference ramp. A mixed queue applies
  saved export presets in arrival order. Jumps between tolerances can cross
  several grouping boundaries. Exact preset repeats also give simple
  memoization an opportunity to reuse answers.

Unlike general routing, the vertices have a fixed linear order and every
subgroup of a feasible group remains feasible. The specialist depends on
this property and the complete, longest-first adjacency lists.

## Specialist and limits

At each cut, take the longest feasible group. Starting with any optimal
partition, extend its first group to this cut. Discard groups it absorbs
and trim any group it crosses. The remainder stays feasible and the number
of groups cannot increase. Repeating the argument gives an optimum with
the same tie order as breadth-first search.

Each call reverses the rows into arrays of nondecreasing costs by group
length. A binary search finds each cut. Exact tolerances are memoized only
as they arrive. For N shades, Q requests and K groups across distinct
requested tolerances, work is O(N² + Q + K log(N+1)) with ordinary
dictionary costs. The quadratic index and the stored paths can outweigh
the benefit on short jobs. Arbitrary directed graphs or additional costs
between groups require a different solver.

Run `python3 -B check.py /path/to/trial.py` with the AQ trial and Python
3.10 or later. The checks compare complete ordered answers and types on both
seeds and enumerate partitions for small palettes.
