# When a read-trace cache sleeps through demand

**Verdict — a useful niche optimization.** The read-path proof holds for
deterministic kernels that see all changing inputs through immutable cell
reads. After the same prefix the next read and eventual result are fixed.
The four-read limit must reject longer paths in full. I found a failure of
the scheduling heuristic, with no wrong answers.

## Independent transfer

The application quotes the least-cost route through 18 stations. Each
evaluation examines 48 directed roads. A vehicle category selects one of
two toll prices. Distance and time rates are also read. The other price
and job serial change every row. A slot is reused, and each port gets its
own serial adjustment. The synthetic graph is built once for all methods.

Every main case starts empty and persists through eight batches. Each
method checks 448 rows, evaluates 384 active rows and emits 768 ordered
triples with 1536 final field reads. The per-port oracle independently
selects prices and recomputes the route. Checks include duplicates, empty
port lists, saved replies after subsequent batches and evaluator deletion,
and separate constant, repeated-read, branching and overlong paths.

Independent competitors are fused evaluation, a single last trace, and a
six-key LRU using the three effective prices. The single trace needs no
schema knowledge. The keyed baseline resolves all four fields once per
active row and does no second read on a miss. Each cache builds one empty
container or slot per case except the six-entry guard, which starts with
two empty lists. It stores at most 24 index/value pairs and six answers.

## A repeatable loss and a bounded repair

After 12 distinct spot quotes, send 36 jobs at a new shared tariff. Change
all tariffs next batch. Twelve misses trigger 36 blind evaluations, which
return the guard to its initial scheduling state. By induction every batch
costs 48 calls. One last trace needs 13. This repeats for arbitrarily many
batches with fresh prices in range.

`Retry` permits ordinary lookups at cooldown positions 1–2, 13–14 and
25–26. A hit restores normal service. A miss consumes one cooldown row
without starting a new miss streak. Two probes let a fresh complete trace
be learned and then validated. Any 13 consecutive identical admissible
paths wholly inside cooldown contain a pair. The wrapper adds a skip test
per active row and a phase test while asleep. It retains no extra result.
An uninterrupted cooldown costs at most six additional lookups, 36 trace
probes, 144 validation reads and 30 logged pairs. Early resumption can
change later cache contents and costs.

| Burst method | Calls | Body or key reads | Probes | Cell checks | Pairs logged | Edits | Shifts | Evictions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Fused | 384 | 1536 | 0 | 0 | 0 | 0 | 0 | 0 |
| Projected key | 104 | 1536 | 384 | — | 0 | 482 | — | 98 |
| Last trace | 104 | 416 | 383 | 1511 | 416 | 104 | 0 | 103 |
| Six-trace LRU | 104 | 416 | 883 | 3091 | 416 | 202 | 490 | 98 |
| Guard | 384 | 1536 | 189 | 609 | 384 | 190 | 16 | 94 |
| Guard with retry | 104 | 416 | 786 | 2514 | 416 | 219 | 28 | 99 |

Probes count candidate traces or dictionary lookups. Key construction
creates 384 tuples. Ordered dictionary edits count inserts, moves and
removals. Internal hash and equality work is opaque. Trace edits count
slot assignments or list appends and pops. Shifts count displaced list
references. These units have different costs.

On the burst, retry used 16 early lookups and resumed eight times. Saving
13,440 road visits must outweigh the wrapper, 597 extra probes, 1905 more
validation reads, 32 more logged pairs, 29 additional list edits and 12
more shifts. The cheaper last trace ties its call count. Sweeping every
combination of 11–13 fresh and 35–37 shared jobs over eight batches each
gave 3096 versus 1176 calls across 3456 active rows. With 13 fresh jobs
the first retry pair straddles the change and loses another 10 hits per
batch relative to an always-on last trace.

## Where to use it

* Four warmed tariffs rotating across jobs cost four calls with either
  six-entry policy or the projected key. The last trace costs 380.
* Interleaving four regular tariffs with scans of eight new prices after
  warmup gives the guard a real advantage. It needs 256 calls versus 380
  for both LRUs and the last trace. It spends 1835 probes, 5432 validation
  reads, 1024 logged pairs, 514 edits and 31 shifts. The difference between
  the two trace policies here comes from protecting recurring results.
* Unique prices differing only on the last read leave all 384 calls.
  Guard validation rises from 756 checks to 1140 with retry, logging
  576 pairs instead of 384. Fused evaluation avoids all of that.
* A decoy pair after four warmed prices and 12 misses causes premature
  promotion and eviction. After 34 more fresh prices the first warmed
  price returns. Retry costs 54 of 68 calls versus 52 for the guard,
  with 840 versus 532 checks. An early hit need not signal a hot phase.

Prefer explicit keys when cheap to derive. Consider traces for expensive
opaque kernels with short paths and stable working sets. Enable paired
retry when long runs plausibly start during cooldown. No timing result
or general superiority follows from the operation counts.

Run `python3 -B independent.py` for the standalone comparison. With the
reviewed `experiment.py` on the Python import path, add `--compare` for
the original six-entry policies and the same retry wrapper around them.
