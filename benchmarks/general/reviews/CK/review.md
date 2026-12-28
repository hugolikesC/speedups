# Online byte frequencies under changing demand

**Verdict — a useful niche result.** The two price-conditional bounds hold
under the stated accounting. I found no incorrect reply. A dense index
can be wasteful when few values are asked for, and single-key memoization
can be wasteful when nearly the whole alphabet is needed. The transfer to
other domains requires an immutable source, a bounded key space, exact
independent point queries, a cheaper shared build at high demand and
defensible relative costs. There is no measured time crossover here.

## Application and competing baseline

An order selects any subset of eight options. Store its exact selection
as one byte. A report asks how many orders match each specified combination
exactly. The mask array is immutable.
Return a tuple of counts after every batch, preserving duplicates, order,
absent masks and empty queries. No engine can see subsequent batches.

The large cohort has 4,096 records and 64 observed masks with a skew to
zero. Both report modes start by requesting masks 0 through 7. A narrow
view keeps refreshing those eight masks. An expanded view next requests
8 through 32 and eventually opens the full report. The brief details view
stops after the second group and a small mixed tail.

The independent **Exact** baseline forms the distinct keys of each live
batch, filters out cached answers, then either fills the missing entries or
builds the complete table before any scan in that batch. It uses the same
distinct limit K throughout, even when the original policy would count
total queries. It avoids speculative scans at the cost of more discovery.
Pure memoization and eager dense indexing provide two additional controls.
This is an application of familiar ski-rental analysis, memoization and
adaptive indexing. The change concerns when to spend bounded lookahead.

Following the original model, for n bytes and prices (premium, extra,
fixed, rate), subtract the common lookup charge. Then G = n − premium
per direct scan, R = n + extra per lazy scan, B = fixed + rate × n per
build and K = floor(B/G). The demo uses G > 0. The original meters
distinct keys for R ≤ 2G and total queries otherwise.

## Improvement — save the inspection budget for a possible decision

For the distinct-key branch, keep a lifetime budget of 2(K + 1) sampled
positions if K < 256. Let r = K minus the current cache size. When r > 0,
sample only if both the batch length and remaining budget exceed r.
Take the longest affordable prefix and debit its length. If its distinct
count exceeds K, promote. At most r distinct values cannot justify a
build. In the intermediate case count how many sampled values are absent
from the cache and promote if that number exceeds r. Otherwise continue
ordinary lazy evaluation. At r = 0 a miss builds the table without scanning.
For K = 0 the first nonempty batch builds immediately.

A successful certificate proves that the union of past and current demand
exceeds K. The original lazy policy would promote in this batch anyway,
after r more scans. If its first-batch prefix would have succeeded, the
new policy sees the same prefix with a full budget. Therefore on the
original distinct branch, Quota performs the same number of builds and
never more source scans. This argument excludes discovery costs. In
particular the per-batch guards, multiple sets and membership tests can
lose work. The budget bounds the sum of sampled positions by 512, even
when there are many batches. The prototype accepts a point callback and
a complete in-place builder, so the discovery rule is independent of how
a count is computed.

## Evidence

Each entry below gives the number of full source scans by single-key count.
The table shows one histogram build for a mode with a **+**. The prices
are (32, 256, 2048, 32), giving K = 32 for the large cohort. Direct
evaluation always makes Q scans. Eager indexing always builds once.

| Mode of use | Q | Distinct | Memo | Original | Exact | Quota | Sampled positions original / Exact / Quota |
|---|---:|---:|---:|---:|---:|---:|---:|
| Details | 39 | 35 | 35 | 32+ | 8+ | 8+ | 0 / 33 / 25 |
| Expanded | 295 | 256 | 256 | 32+ | 8+ | 8+ | 0 / 33 / 25 |
| Two refreshes before details | 103 | 35 | 35 | 32+ | 8+ | 32+ | 0 / 97 / 64 |
| New values beyond sample | 105 | 35 | 35 | 32+ | 8+ | 32+ | 0 / 99 / 66 |
| Full opening batch | 71 | 66 | 66 | 0+ | 0+ | 0+ | 65 / 65 / 65 |
| Narrow view | 392 | 8 | 8 | 8 | 8 | 8 | 0 / 392 / 64 |
| Filtered cohort, 192 records | 52 | 4 | 4 | 48+ | 4 | 4 | 0 / 52 / 0 |

In the details view Quota saves 98,304 input bytes supplied to count.
Both methods also histogram 4,096 bytes. The original uses 40 table reads
including the triggering reread, 33 miss callbacks and 352 table writes.
Quota uses 39 reads, eight callbacks and 328 writes, plus a 25-position
sample, 25 set insert attempts and 25 membership probes. Exact makes 33
set insert attempts and 33 probes and accumulates 33 temporary list entries.
All return the same 39 positions.

With Q times the common lookup cost removed, use G = 4,064 per direct
scan, R = 4,352 per lazy miss and B = 133,120 per build. In details alone
the original costs 272,384 and Quota costs 167,936. Direct costs 158,496,
memo costs 152,320 and eager costs 133,120. Even the improved rule loses
to all three fixed choices in this near-threshold example.

For one expanded and one narrow report on separate snapshots, the two
modes have the same first batch. Over the 687 outputs, the modeled totals
are 307,200 original, 202,752 Quota, 266,240 eager and 1,148,928 memo.
Quota samples 89 positions across three sets and makes 25 membership
probes. Exact reaches the same scan and build counts with 425 sampled
positions. These are conditional comparisons before planner charges.
For example, beating eager on this pair requires the net unpriced overhead
to fit within 63,488 model units. The mix of reports matters.

## Adverse families and limits

* Two 32-key refreshes consume 64 of 66 sample positions without any new
  key. Only two positions remain when 25 new keys arrive. Quota ties the
  original on source work and pays extra for discovery. Hiding all new
  values after 66 repeated positions produces the same failure.
* In the 192-record cohort, G = 160 and R = 448. The original chooses
  total-query metering. With 13 batches of four masks it spends 15,872
  core units against 1,792 for memo. The distinct competitors are shown
  here as alternatives outside the dominance proof. More generally set
  B = 4tG and send t + 1 such batches. The original spends 2B against
  4R for memo, a ratio of 5t/7 after subtracting common lookup costs.
  This grows arbitrarily with the price parameter. The original batch
  bound compares only to direct and eager, so it survives this test.
* The distinct bound also survives. Before promotion the distinct count
  U is at most K, so the cheapest comparator costs at least UG. After
  promotion the cheapest costs B and the policy spent at most KR + B.
  These arguments rely on R ≥ G > 0. They make no wall-clock claim.

## Accounting and replay

Each engine keeps the immutable input by reference, starts with constant
setup and keeps at most 256 answers. The original and distinct competitors
compute an integer threshold. Each batch incurs dispatch and one output
map, with Q output positions overall. The demonstration prints nonempty
planning checks, sets, sampled positions, cumulative per-set distinct
entries, cache membership probes and temporary missing-list entries.
Each sampled position costs one set-add attempt. Prefix slices can copy
up to the sampled length. Each set and list is discarded after use.

A scan supplies n bytes to count. Each build supplies n bytes to a temporary
histogram with n updates, releases its 64 distinct entries and writes
256 initializers plus 64 updates to the answer table in these scenarios.
Lazy inserts are additional. Terminal disposal releases 256 entries after
a build or U for memoized answers without one. The output reports actual
source passes from a separate observer run. Table traffic is derived from
those events and the fill rule. Callbacks count Python dictionary misses.
The memo control uses a library cache. Verification scans and observer
bookkeeping are outside the algorithms.

Run `python3 -B independent.py` for the standalone demonstration. The
review comparison additionally puts the reviewed directory on the import
path and runs `python3 -B independent.py --target`. It imports only
`Online` from the inspected module. Ordinary-byte runs interleave methods
and check saved tuples against direct counts after dropping the engines.
The additional checks cover every length-four sequence on three keys,
every two-batch split, K from 0 through 3, alphabet boundaries, empty
streams and the four-mask family through t = 128.
