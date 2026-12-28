# Evaluate a batch of previews one record at a time

An ordered list contains records with independent group controls. Each
request chooses one integer per group and a prefix length. For each record
in that prefix, the requested operation depends only on its fixed value
and the integer for its own group. The result is a tuple of complete reply
tuples in request order. Operations include packing by carton size, counting
an event byte in a log and fitting a title to a width.

This method requires the whole batch and pure operations. Another use is
batch rendering of shipping labels. Different print templates may assign
different widths to each product category. A product name formatted at a
particular width can serve every template that displays it at that width.

## Change the direction of reuse

The record dictionaries in `strong` look up a result for each requested
cell. The lazy group prefixes in `optimized` keep a current view and repair
it when settings change. The eager group patches in `competitor` restore
complete groups and freeze a snapshot. Both view methods can revisit the
same positions many times when old settings return.

Here each record contributes a column to a matrix of previews. A group
has a fixed list of indices selecting its local results for each preview.
Python's `itemgetter` applies this list to successive records of that group.
A transpose with `zip` produces reply tuples. Changing the order of requests
does not force old values to be installed again. This combines standard
batching, dictionary encoding, indexed selection and matrix transposition.

For example, suppose the longest requests for three profiles have lengths
5, 4 and 2. A supplier uses carton sizes 6, 8 and 6 in these profiles. Its
plan stores sizes 6 and 8, endpoints 5 and 4, and indices 0, 1 and 0. At
record zero an order for 19 units gives local results (3, 1) and (2, 3).
The first result serves both the first and third profiles. At record four
only size 6 is needed. Any placeholders in invisible cells disappear when
the replies are trimmed.

## Why the construction is exact

1. If a settings tuple is wider than the longest requested prefix, keep
   only the groups present in that prefix and renumber them consistently.
   No removed setting can affect a visible result. Collapse identical
   profiles to their maximum length. Each shorter request is a slice.
2. Sort these profiles by decreasing length. For one group, the first
   appearance of a setting gives its maximum endpoint. Endpoints therefore
   decrease or stay equal in first-appearance order. At record index i,
   remove trailing settings with endpoint at most i. Every remaining
   setting is needed by at least one visible profile, and every visible
   profile's setting remains. Index positions of retained settings never
   change. One setting can simply repeat its result across the column.
3. Work in a single rectangle when its area is at most twice the sum of
   the collapsed lengths. Otherwise end each band of records at the median
   remaining length, using the shorter median for even counts. At least
   half the profiles cover the whole band and at least half finish there.
   Remove finished profiles and build fresh plans for the next band.
   Each record belongs to exactly one band.
4. Trim each transposed fragment to its visible length and concatenate
   fragments in increasing record order. Restore original request order
   and lengths. Returned values are immutable, so sharing is safe.

For event bytes only, a record with d required codes and L bytes gets a
256-bin histogram when d is at least 16 and (d − 1)L is at least 256.
Incrementing the bin for every byte counts every code exactly once per
occurrence. A second selection plan addresses bins by code. The inequality
compares repeated input spans with one scan plus bin initialization. The
16-code floor is a heuristic because a Python increment and a native byte
scan have different costs. This shortcut depends on the small byte alphabet.

## Work and limits

Let E be the number of results requested, U the sum of the longest lengths
for distinct profiles, D the number of distinct requested record and
setting pairs, and P the number of such profiles. The transposed rectangles
have at most 2U cells by the half-coverage argument. For G represented
groups, planning examines at most 2GP group settings since band widths
halve. It also examines at most one setting per rectangle cell because
every planned group has a row in that band. Each endpoint is removed at
most once per plan.

There are D ordinary evaluations except where a single histogram replaces
all the evaluations for a record. This matches the record dictionaries'
evaluation count on ordinary rows. Setup includes reading requests,
projecting or hashing settings tuples, expected constant-time dictionary
operations after hashing, and O(P log P) sorting. Transposition and output
slicing take O(U + E) work. Temporary columns and snapshots can retain
O(U) references in addition to the requests, profile keys, outputs and
computed values. The method can use substantially more memory than a
single live view. It cannot serve a stream whose future requests are hidden.

The following counts come from the visible inputs. Cells include invisible
positions. Byte spans compare one native count per distinct pair with the
histogram rule, excluding bin initialization and indexing.

| Seed | Job | E | U | D | Cells |
|---|---|---:|---:|---:|---:|
| 1 | Packing | 11,076 | 9,282 | 750 | 14,127 |
| 1 | Factory log | 8,400 | 4,800 | 717 | 4,800 |
| 1 | Titles | 7,156 | 3,894 | 544 | 5,824 |
| 1 | Diagnostic scan | 4,958 | 4,958 | 4,958 | 5,632 |
| 2 | Packing | 10,509 | 9,139 | 791 | 14,076 |
| 2 | Factory log | 8,400 | 4,800 | 746 | 4,800 |
| 2 | Titles | 6,775 | 3,464 | 562 | 6,496 |
| 2 | Diagnostic scan | 4,954 | 4,954 | 4,954 | 5,568 |

The two diagnostic scans have no repeated pair. For seed 1, 155 histograms
reduce the summed byte span from 237,984 to 15,024. For seed 2, 157 reduce
it from 237,792 to 13,104. These counts do not predict elapsed time.

In the repeated twenty-size example, a group of 16 orders cycles through
20 settings three times beside a fixed group of 16. The 16-entry eager
patch cache clears before each reuse, requiring 976 evaluations including
the fixed group. The batch requires 336, as do record dictionaries. In
the fresh-divisor example all 3,441 pairs differ. Direct computation avoids
all planning and transposition there. Sparse changes to cheap records can
also favor a live view. Large settings tuples can make hashing expensive.

## Reproduction

After inspecting the two source modules, run
`python3 -B check.py trial.py competitor.py` with their respective locations.
The check compares the complete nested types and values of four methods
against direct evaluation on both visible seeds and fifteen additional
cases. It derives work counts from the input shapes independently of timing.
