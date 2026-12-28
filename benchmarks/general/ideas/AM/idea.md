# One index, one challenger, one signed balance

An editor or service can afford one derived index at a time. Every request has
an exact direct method. Buying an index for the wrong version can waste its
construction cost **and** displace a valuable resident. Charge the next
replacement for both risks, without keeping a history of cold keys.

## Contract and rule

Use immutable inputs with cheap, unique integer version IDs. A key always
denotes the same input, index type and positive integer lifetime price `b`.
Different keys may have very different prices. Each sequential query reveals
nonnegative integer costs `d` (direct) and `h` (indexed) before service.
Both methods must return the same answer without observable side effects.
No predictions, partial indexes,
background builds or extra slots. Both policies start empty. The offline
comparison may know the future, switch arbitrarily and bypass its one index.

Subtract the common floor `min(d,h)` from each query. The remaining cost of a
direct call is `s = max(0,d-h)`. A useful hit costs zero above the floor.

1. If `s = 0`, use direct. On a useful resident hit use the index. Neither
   changes the balance.
2. On a miss, spend `s` first to bring any negative balance toward zero.
   Positive balance backs one challenger. An unrelated miss cancels this
   credit unit for unit. Any remaining demand backs the requesting key.
3. If that key reaches its own price, drop the resident, build and use the new
   index **on this query**, set the balance to minus its price and discard any
   excess. Otherwise use direct and retain the adjusted balance.

`Gate.choose` needs two IDs and one integer. Each query costs one price quote,
at most two ID comparisons, four numeric comparisons, one balance addition
or subtraction and two field writes, plus dispatch. Use bounded machine-size
prices and IDs for constant work. No index is read to discover reuse. A cold
sequence of distinct keys with each saving below its price buys nothing.
Even then the decision overhead remains.

An index pays for itself if the savings on calls actually served by it cover
its price and policy overhead. From empty with constant positive saving, the
gate buys on call `ceil(b/s)`. The earlier direct calls are sunk costs.
Ignoring metadata, break-even for that run is `2 ceil(b/s) - 1` calls.

## Loss bound

For any finite stream let `A, D, OPT` be online, always-direct and optimal
offline costs **above the floor**, including builds and disposal. Then
**A ≤ min(2D, 3 OPT)**. Add the common floor once to recover total work.
Bookkeeping is separate, adding at most linear work in the number of calls.

Every purchase consumes at least its price in fresh demand since the last
purchase, including the triggering call. Thus purchases sum to at most D
and direct service costs at most D.

For the second bound let O be the offline resident, with price zero for
empty. Use potential `3 b(O)` plus this offset.

| Balance | O matches the indicated key | Otherwise |
| --- | ---: | ---: |
| Negative, magnitude g, online resident | −2g | +g |
| Positive, magnitude k, challenger | −k | +2k |
| Zero | 0 | 0 |

Potential starts at zero and stays nonnegative because each magnitude
is at most the corresponding price. An offline switch to J raises it by
at most `3 b(J)`. The offset can rise only by losing a match to O, hence
by at most `3 b(O)`, canceled by dropping the old base term.

With O fixed, charge one virtual direct unit per unit of demand processed,
stopping at purchase. This covers actual direct work and can overcharge
the triggering call. Each unit increases the offset by at most two.
If offline hits, the online miss requests O. Depleting resident protection,
canceling a different challenger and growing credit for O then **decrease**
the offset by one, two and one respectively. Thus amortized rent is at most
three per offline miss unit and zero on offline hits. At admission the offset
drops from −b to −2b if O is the new key, or from +2b to +b otherwise.
That pays for construction. Summing proves the bound.

## Reproducible comparisons

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10+.
The programs compare full ordered answer lists. Count logical source and
index slots read, written or retired, including final retirement. Trace
construction and input storage are common. Prices follow from the loops.
This model omits interpreter overhead, arithmetic, allocation details and
physical cache effects. It gives no elapsed-time guarantee.

| Application on n items | Direct reads | Indexed reads | Lifetime price |
| --- | ---: | ---: | ---: |
| Integer interval sum, width w | w | 2 | 3n + 2 |
| Arrivals on one of 16 routes | n | 1 | 3n + 32 |
| Follow t graph successors, 0 ≤ t ≤ 255 | t | twice the population count of t | 28n + 16 |

The prefix table writes and retires n+1 entries. The route histogram adds
a read and write per event plus setup and disposal of 16 counters. The jump
table keeps eight row references and seven new rows, each built by two reads
per entry. Its first row borrows the source.
Signal intervals are half-open with 0 ≤ start ≤ stop ≤ n. Route IDs and
queries lie in 0 through 15. Each graph successor and starting vertex must
be a valid zero-based vertex index.

Hot uses 128 requests to one version. Switch uses five 64-query phases,
version A, distinct new versions, B, more distinct versions, A. Cold uses
128 distinct versions. Each cell lists **direct / online / offline** slot
operations. Online makes one, three and zero builds respectively.

| Application | Hot | Switch | Cold |
| --- | ---: | ---: | ---: |
| Signal | 12416 / 996 / 642 | 38776 / 21458 / 20262 | 18832 / 18832 / 18832 |
| Routes | 16384 / 925 / 544 | 51296 / 27447 / 26208 | 24480 / 24480 / 24480 |
| Walk | 19104 / 2792 / 1986 | 48336 / 26611 / 23848 | 19104 / 19104 / 19104 |

The checker keeps minimum offline cost per resident. For each call it may
keep any resident and pay service, or install the requested key from the
cheapest prior state. Any earlier purchase can wait until its first use.
It also checks all 19,531 traces of length zero through six over five priced
requests.

## Where it loses

* On 101 width-three queries over 33 samples, the last call triggers a
  build. Work is 403 versus 303 direct. With unit saving and price B, stopping
  after B requests costs 2B−1 above the floor versus B.
* Give keys X and Y price B and unit savings. After B requests for X,
  repeat 2B for Y followed by 2B for X. Each subsequent run costs 3B−1
  while offline can retain X and pay 2B per pair. The ratio approaches three
  as both B and the number of repetitions grow.
* The guarantee is cumulative. A price-1000 purchase can shield a stale
  resident for 1000 unit misses even if the next key costs just one to buy.
  Conversely, with 32 isolated cheap requests alternating with returns to
  the expensive key, protection costs 1032 versus 33032 for immediately
  replacing on each request when savings equal prices.
* Unknown early exits, expensive version discovery, changing prices and
  multi-index caches require separate analysis. An inaccurate price model
  can lose even on long runs.

The ingredients draw on ski rental, Boyer–Moore majority cancellation,
weighted cache eviction and potential-based online analysis. The application
indexes are standard prefix sums, histograms and binary lifting. No priority
or novelty claim is intended.
