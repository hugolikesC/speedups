# Review of second-visit prefix indexing

**Verdict — useful niche result.** The 3/2 unit-cost bound holds for ordinary
equality and its stated fixed-prefix comparator. A table of shipping offers
sorted by price gave a substantial reduction against direct search. Immediate
incremental indexing did better there. One cached answer beat both prefix
rules by a wide margin on a repeated lookup beyond the cap. The choice of
competitor matters.

## Correctness qualification

Require equality to be an **equivalence relation** over all stored and
requested keys, with stable compatible hashes. Reflexivity and hash
consistency alone, as written, leave a counterexample. Compare integers
by distance at most one and give them all the same hash. On rows 0, 1 and
queries 4, 4, 2, the direct results are −1, −1, 1. The reviewed index returns
−1, −1, −1. It merges 1 into 0 on the second pass, though only 1 matches 2.
If tolerant matching matters, keep direct search or use a suitable range index.
All prefix variants here share this limitation.

## Competing rules and work counts

The new application finds the cheapest shipping offer for each requested
zone. The 384 rows contain three offers per zone, cheapest first. Repeated
zones in the data make the first-match rule observable. Queries arrive one
at a time. **First** inserts each eligible row as soon as it is scanned.
**Last** keeps just one requested key and answer, including misses. It clears
and replaces the single entry on a failed lookup. Neither uses future requests.

Each row projection with its comparison, dictionary insertion attempt and
dictionary probe costs one unit. All methods start empty. **Second** is the
reviewed engine, shown as projections + insertions + probes. **OPT** is the
cheaper of direct search and every permitted fixed nonempty prefix built up
front at two units per row plus one probe per request and any tail scans.
The mixed column is an exact expectation.

| Requests | Count | Direct | OPT | Second | First | Last | Mixed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Distinct zones 32–127 | 96 | 7728 | 351 | 255+127+94 = 476 | 351 | 7919 | 435 |
| Absent once, then first zone | 64 | 447 | 447 | 385+1+62 = 448 | 831 | 450 | 1727/3 |
| Two different absent zones | 2 | 768 | 768 | 768+384+0 = 1152 | 769 | 771 | 3071/3 |
| Zone 127 repeated, cap 8 | 128 | 16384 | 15504 | 15376+8+126 = 15510 | 15503 | 256 | 46525/3 |
| First zone three times | 3 | 3 | 3 | 2+1+1 = 4 | 4 | 4 | 4 |

For a repeated key at depth d above cap K, the prefix methods pay at least
q(d−K) tail projections. Last pays d+q units. Taking q=d and constant K makes
the ratio unbounded. Conversely, Last repeatedly scans for changing keys.

Discovery uses only scan positions. Setup is one empty dictionary and
constant scalar state. Mixed additionally needs one independent uniform
trit per engine. The demo evaluates both branches with exact weights.
The program prints projections, insertions, probes and retained entries for
each rule. On the distinct zones, Second retains 127 entries, First 128
and Last one. Hashing, resizing, scalar control, random choice and the
single-entry clears are outside the unit sum. Last clears once per insert.
The mixed rule can lose the original protection against a single deep scan.
No elapsed-time or memory improvement follows from its expected bound.

## Improvement to 4/3 in expectation

Choose First with probability 1/3. Otherwise run Second with one change.
On request two, omit insertion of the **last revisited** row. This is
detectable during the scan because the row either matches or ends the old
seen prefix. The ready prefix stays contiguous, one row shorter. Later
queries use the ordinary second-visit rule starting at this boundary.
Each branch maintains earliest indices by inserting in order. The workload
must be fixed independently of the choice.

Let q be the request count. Clip each direct depth at the eligible prefix
length K to obtain y. Let T sum the discarded tails, A and B be the two
largest clipped depths, and S sum y−1 over all remaining depths. Empty
data, zero cap and no queries are immediate. One request costs 4A/3 + T
in expectation. For q ≥ 2 and K positive, the costs are

- First = 2A + T + q − 1.
- Second = A + 2B + T + q − 2.
- OPT = A + B + T + q − 2 + min(2,S). The fixed-prefix cost is minimized
  at B since the two deepest queries alone pay for any shorter prefix's
  missing rows, and longer prefixes cost at least as much.

Let g be the smaller of the first two clipped depths. Compared with Second,
the deferred branch saves one insertion until a later query reaches g.
If none does, its difference δ is −1. Otherwise it pays one extra projection
and restores the insertion. At g=1 it also saves one probe, giving δ=0.
At g>1 the difference is +1, but three queries now reach g, so S ≥ 1.
After that revisit the states coincide.

With E the mixed expected cost, substitution gives

    4 OPT − 3 E = T + q − 3 + 4 min(2,S) − 2δ.

For two queries δ=−1. For three or more the only positive δ forces S ≥ 1.
The expression is nonnegative. Three first-position hits attain equality.
A particular random draw can cost more than 4/3 of OPT.

### Limit of this improvement

In the restricted model where an online scan can retain only paid prefix
entries, this factor is asymptotically tight for an unknown horizon. Take
N distinct opaque keys, full cap, and either one or three distinct missing
queries with the same first request. Let M be the expected number indexed
after request one. Cost is at least N+M on the short history. On the long
history each unindexed row must be scanned again, then either indexed or
scanned a third time. Cost is at least 3N−M. The corresponding OPT values
are at most N and 2N+3. Adding the inequalities forces any common expected
factor to be at least 4N/(3N+3). This argument excludes summaries, retained
unindexed projections and other ways to rule out a row.

## Replay

Run `python3 -B independent.py` alone or append the reviewed
`experiment.py` path to exercise its actual class. The check tries 12,417
small histories with caps, duplicates, misses and empty cases. It verifies
the cost identities, both bounds, exact ordered replies, reverse replays
and saved replies after releasing engines. It also reproduces the separate
nontransitive equality failure. The randomization follows the usual online
rent-or-buy idea. No novelty claim is made.
