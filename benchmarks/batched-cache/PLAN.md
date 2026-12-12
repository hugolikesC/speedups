# Does deferring eviction until a batch ends pay for itself?

Consider a pure lookup with a cache of 16 results and a sequence of
complete request lists. Each answer must be in its requested position.
The same ID always has the same answer. The next list is unavailable until
the current one is finished. The usual least recently used policy (LRU)
admits each new answer and makes room immediately.

Our primary comparison is [scratch versus lru](controls.py), measured on
complete cold streams. Scratch delays eviction until the current list
is done. The comparator wraps the same function in Python's
`functools.lru_cache`, once per stream. Direct uses `list(map(...))`.
Ordered uses an explicit OrderedDict under LRU. All three are useful
controls. The primary method stays fixed regardless of any later ranking.
We wrote the protocol and primary implementation before looking at any
application inputs for this study.

## What can be guaranteed?

All caches must retain exactly the IDs of the LRU cache at list boundaries.
For scratch, updating last-touch order on each access and trimming only
at a boundary leaves the same last K distinct IDs. On the next list, one
evaluation is necessary for each distinct ID absent at that boundary,
if computation and exact reuse are the only allowed actions. Scratch
attains that lower bound. It may require K plus all distinct new IDs
within a batch. The final trim must release excess results before yield.

Strict alternatives have at most K resident results during service, serve
in request order and admit each miss. They cannot consult the output as
a second cache. They face a different lower bound. The memory distinction
matters if answers are large or many batches remain in flight.

## Freeze and measure

- Six authors each supply a pair of application workloads. Their
  directories are G, I, J, K, L and M. Inputs use seeds 131047 and
  700823. N supplies an additional pair drawn from public Git history.
  Workload hashes and admitted source versions must be recorded before
  timing. Keep all valid streams, including cheap ones and losses.
- Each cold run takes an evaluator, a one-pass iterable of ordinary lists
  of plain string IDs and a positive capacity. It yields a fresh list
  for each batch. Values are plain strings, bytes, integers or None.
  The evaluator is immutable, deterministic, pure and total. Successful
  answers are shareable. Caller-owned lists may change after a yield.
- B, C, D, E, F and R are secondary method slots. Screen the primary,
  controls and candidates with a common contract and independent probes.
  Record any excluded implementations. If scratch fails, report the
  failure and do not substitute a better candidate for it.
- Start the timer before construction, stop after fully collecting the
  output, and verify every value, type and input outside the timer. Count
  evaluations in a separate pass. Exclude workload generation, including
  reading Git history. Set PYTHONHASHSEED to 280173.
- Use [balanced orders](../balance.py) with two warmups and twice the
  number of admitted methods in measured rounds. Report raw trials,
  medians and all observations. Use the median for each independent
  stream and seed. Compare sums of those medians and equal-weight
  geometric means. Count wins, ties, losses, wins above 10% and the
  worst observed slowdown. Report direct, LRU, and the fastest control
  among direct, LRU and ordered for each observation with hindsight.
- The primary outcome is the sum of medians ratio, LRU time divided by
  scratch time, across the 24 observations on CPython 3.15 at 16 entries.
  Repeat at 64 entries and on Python 3.10 and 3.13 as sensitivity tests.
  Report Git separately. Results on related seeds from one machine are
  descriptive. No threshold makes them a universal time guarantee.
