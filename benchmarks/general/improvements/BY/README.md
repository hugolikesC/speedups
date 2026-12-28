# Sharing complete batch answers from an immutable catalog

When the same set of requests recurs, the useful unit to reuse can be
the entire tuple of results. This also works for rows containing many
different requests. In another common case, several distinct catalog
records produce the same answer. If the entire catalog does so, the row
length determines the complete result.

For example, a form renderer could translate field IDs to immutable labels
for each panel. Billing and shipping panels with the same ordered fields
can share a label tuple. In a view where every field has the same
placeholder, panels of equal length can share the placeholder tuple even
if their fields differ. The method requires pure conversions, valid IDs
and immutable results that callers may share.

## Two ways to prove reuse

The input to `improved` is a tuple containing a conversion tag, a catalog
and rows of integer IDs. Each call starts fresh. The implementation uses
the existing kit sum, RGB hex and notice joining conversions.

* **One possible value.** When the catalog has at most twice as many
  entries as there are rows, convert it once. If the first and last
  values agree, check the entire table for equality to that value. All
  outputs within a job have a single plain type, either integer or
  string. If every value agrees, every ID at every position gives that
  value. Construct one tuple per distinct width, including the empty
  tuple. Reading any individual ID is unnecessary.
* **One representative per second ID.** Otherwise, or when the table has
  multiple values, use the second ID of each row of length at least two
  to find a previous input and reply. This choice lets rows with a shared
  first ID use different slots. Reuse requires the identical row object
  or full tuple equality. A matching second ID alone is insufficient.
  Equality preserves all positions, including duplicates, so the entire
  previous reply is valid for this call's fixed catalog.

On a miss, a uniform row can still use tuple repetition. If the stored
row was uniform and the widths agree, a failed comparison already proves
the new row mixed. Both rows have the same second ID, and there is only
one uniform tuple of that width containing it. Otherwise check both ends
against the second ID and verify a possible match with a full count.
Mixed rows use an indexed gather. Each miss replaces that slot's
representative. Empty and singleton rows have direct handling. All
outputs preserve order, and no saved tuple is changed.

For a catalog larger than twice the row count, a dictionary converts
each ID on first request. This skips the catalog equality test. The
threshold bounds speculative conversions by the number of batches,
even when a few very wide rows make the number of positions enormous.
It is a heuristic. Dense requests to a large catalog may pay for many
dictionary misses.

## Comparison and bounds

The verified uniform batches method uses a table, a full count after
sample tests and tuple repetition. The independent uniform catalog batches method
also caches one uniform block per ID and converts records on demand
when there are more records than positions. The implementation here
uses those established techniques, extending reuse to mixed templates
and proving when an output can ignore all the input IDs. It avoids a
preliminary pass to add up row lengths.

Let B be the batch count, K the catalog size and N the number of
positions. The dense path performs K conversions. The sparse path
performs one per distinct requested ID. For a dense catalog with one
output value, after conversion and checking equality, the work is
O(B + W) with expected constant dictionary operations, where W is
the sum of the distinct widths. For B mixed rows all of width L,
this can replace B times L output positions with just L. Conversion
cost and comparisons of long results remain additional work.

For general catalogs, an identical representative costs constant work
to reuse. A fresh but equal tuple can still require a linear comparison.
A miss can pay for comparison, verification and gathering. Total row
work is O(B + N) for ordinary integer indexing and expected dictionary
costs. The dense table and slots take O(K) references, or O(D) for D
requested IDs on the sparse path. The return value contains B row
references plus the distinct materialized rows. No state crosses calls.

There is a lower bound for arbitrary independently supplied rows. If
two IDs have different results, changing any unexamined position to an
ID with a different result changes the required answer. Exact evaluation
must therefore account for every position in the worst case. Repeated
references to a single immutable input or a proof of one possible output
remove a premise of that argument.

## Checks and limitations

Run `check.py` with the original trial module and the competitor module
as its two arguments. It compares all five methods on both supplied
seeds, checks exact types and all positions, exhausts rows of length
zero through six over three IDs, and rechecks saved replies after
catalog changes.

The counts below sum row lengths once per distinct tuple object in a
returned answer. They exclude the outer tuple, discarded temporaries,
verification, conversions and bookkeeping.

| Input | Original optimized | Independent competitor | This method |
| --- | ---: | ---: | ---: |
| One output value, each of three conversions | 2025 | 2025 | 225 |
| Two recurring mixed templates | 3072 | 3072 | 256 |
| Sparse requests | 1300 | 1000 | 800 |
| Alternating conflicting rows | 3096 | 3096 | 3096 |
| Banded image, first seed | 8920 | 6690 | 6690 |
| Banded image, second seed | 7920 | 6534 | 6534 |

On all eight supplied jobs the new method and the independent competitor
retained the same number of row positions. Only the banded jobs showed
sharing there. The extra opportunities above come from constructed
inputs. The sparse example requests three IDs among 600 records in
seven rows with 1300 positions. The two earlier table methods and the
competitor convert all 600, while this policy converts three.

Two mixed rows that agree except near the end and alternate in one slot
can force repeated long comparisons, failed uniformity tests and full
gathers. Uniform rows of changing widths can also defeat reuse. The
extra bookkeeping may lose to a plain gather or the uniform block cache.
These work counts do not establish elapsed-time gains.
