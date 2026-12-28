# When should an online query build an index?

A user explores many versions of a dataset but does most of the work on
a few. Seeing a version twice gives some evidence of demand. The amount
of work in those requests gives more information.

## Inputs and answers

`cases(seed)` returns four jobs. Each is `(kind, versions, requests)`,
where versions are immutable integer tuples and requests are ordered
triples `(version_number, a, b)`. The zero-based version number identifies
one stable input. All three functions return a tuple containing every
answer in order, including repeats. Each call starts fresh.

| Kind | Request on n entries | Direct method | Shared index |
| --- | --- | --- | --- |
| sum | Sum meter samples in [a, b), 0 ≤ a ≤ b ≤ n | Slice and sum | Prefix totals |
| recent | Does event code b occur from offset a onward, 0 ≤ a ≤ n? | Suffix membership | Last offset by code |
| walk | Follow b transitions from vertex a, 0 ≤ b ≤ 255 | Follow each link | Successor powers grown on demand |

For a walk, every vertex and successor is a valid index into the same
transition vector. Each new row doubles the jump length by following
two jumps from the preceding row. The first row borrows the input.

## Online decisions

`direct` always scans. `strong` scans the first request to each version,
builds on its first reuse and retains every index until the job ends.
It avoids construction for singletons and never evicts. `optimized` uses
the same builders and lookups with one resident and one signed balance.
It never inspects later requests.

* Bypass for nonpositive estimated savings. Otherwise a resident hit uses
  the index without changing the balance.
* On a miss, use the saving to pay off any negative balance. A positive
  balance backs one challenger. A different key cancels its credit before
  accumulating any excess for itself.
* Once the challenger's credit reaches its build price, release the old
  index and use the new one immediately. Set the balance to minus the
  new price to protect that investment. Otherwise scan directly.

For interval width w, a suffix of length r and a walk of t steps, the
respective saving estimates are w−2, r−1 and `t - 2*t.bit_count()`.
Prices are 3n+2, 3n+1 and
28n+16. These approximate source reads, index construction and eventual
release. The walk price allows for all seven extra rows. A partial table
can cost less. Slicing, early membership hits, integer sizes, hashing,
allocation and interpreter overhead make these imperfect estimates.

For example, a ten-sample full sum offers eight units against a price of
32. Four consecutive such requests build on the fourth. Eight identical
requests alternating between two versions cancel in pairs and never build.
The all-version control builds twice and serves six more hits.

## Costs and limitations

The gate uses two IDs and a balance plus one O(n) index. The control uses
a slot per version plus all admitted indexes. Both materialize all replies.
Builds take linear work for the bounded step limit. Indexed reads take
constant expected work for sums and membership, or work proportional to
the number of set bits after growing the walk table. Scans cost O(w),
O(r) or O(t). Each admission consumes at least its price in fresh estimated
demand. Thus total quoted purchases cannot exceed total positive savings.
This accounting gives no elapsed-time guarantee.

The first three jobs alternate sustained queries on a working version
with short previews of other versions, then switch focus. The fourth
compares two meters at matching intervals, the cancellation case above.
Short previews favor selective admission. If many versions keep returning,
retaining them all can be much better. Cheap queries may favor direct work.
No index or policy state survives a call.

Run `python3 -B check.py` with Python 3.10+ in this directory. Checks cover
seeds 1 and 2, independent ordered replay, retained replies, empty inputs,
duplicate codes, threshold crossings and all supported walk lengths.
