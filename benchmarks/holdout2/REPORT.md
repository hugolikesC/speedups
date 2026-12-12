# AdaptiveMap revision 2 on a sealed holdout

**AdaptiveMap beat direct mapping on 6 of 11 workloads. It beat the
fastest fixed alternative for that workload on 1 of 11.** All output
and invocation-counter checks passed. This is one run on generated
data, with a mix of substantial wins over direct mapping, near ties
and clear losses against specialized alternatives.

The strongest lesson comes from two HTML decoding workloads with
identical repetition patterns. Both had 1,024 inputs, 275 distinct keys
and 749 avoided calls. When expensive entity-rich strings repeated,
the adaptive median was 370 µs versus 9,187 µs for direct mapping.
When the expensive strings occurred just once, it took 3,200 µs versus
3,153 µs direct. The time saved depends on which evaluations disappear.

## What was fixed before testing

The fixture generator, operation definitions, seeds, trial order rules,
baselines and measurement code in [sealed.py](sealed.py) were hashed
before the implementation was frozen. The validation author had seen
the earlier implementation and had run a prior holdout. The second
set used new functions and distributions. Its cases remained undisclosed
to the revision author until the freeze. Only the independent baseline
self-check ran before the freeze. The sealed script was unchanged for
the measured run.

The target was `speedups/adaptive.py` at commit
`9aa661d9842e9a89180fcd388e3559765272036f`. Both file hashes were
verified before and after the run. The benchmark also recorded the
hash of the implementation it actually imported.

| File | SHA-256 |
| --- | --- |
| Test | `11c82dc1325f03c2888d092b6e465512eb3ecba2772167a01043b1e5bdce07ab` |
| Implementation | `fe0fd5bfb073bf3119f23a4026b015fd6fd5195b2841aacc07287d8a1c378da5` |
| [Raw result](result.json) | `92a12577fbeafe384f860a27142f08d98874c6f1e1f08b1eff446ec176ae8da9` |

## Median wall time per batch

The table uses microseconds. Saved is the median number of AdaptiveMap
calls avoided relative to evaluating every record. A final-column ratio
above one favors AdaptiveMap. The fastest baseline was chosen separately
for each case after observing all method medians, giving the comparison
the benefit of hindsight.

Case | N | Unique | Direct µs | Group µs | Cache µs | Factored µs | Adaptive µs | Saved | Best | Best / adaptive
---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:
access-bits | 6144 | 128 | 64.67 | 253.52 | 206.73 | — | 72.60 | 62 | direct | 0.891×
square-side | 4093 | 4093 | 703.02 | 905.38 | 845.42 | — | 729.08 | 0 | direct | 0.964×
barcode-cycle | 2890 | 289 | 2895.38 | 427.04 | 420.71 | — | 415.44 | 2601 | cache | 1.013×
encoded-tail | 3400 | 3200 | 863.23 | 1211.33 | 1227.75 | — | 920.90 | 0 | direct | 0.937×
box-layout | 3456 | 1172 | 1782.25 | 943.58 | 895.48 | 1699.12 | 1066.23 | 2284 | cache | 0.840×
wire-check | 2055 | 1320 | 176.75 | 563.40 | 518.04 | 107.29 | 199.73 | 24 | factored | 0.537×
entities-common | 1024 | 275 | 9187.19 | 359.12 | 347.10 | — | 369.52 | 749 | cache | 0.939×
entities-rare | 1024 | 275 | 3152.50 | 3175.71 | 3176.35 | — | 3200.10 | 749 | direct | 0.985×
small-ratios | 7 | 2 | 6.08 | 2.50 | 6.25 | — | 3.29 | 5 | group | 0.760×
wrapping-drift | 480 | 213 | 7126.60 | 3171.06 | 3206.38 | — | 3217.94 | 267 | group | 0.985×
address-burst | 4096 | 2090 | 746.15 | 527.02 | 504.21 | — | 646.50 | 2006 | cache | 0.780×

The only win over the fastest alternative was narrow. On cyclic barcode
checks AdaptiveMap took 415.44 µs versus 420.71 µs for caching, and was
faster in 15 of 20 rounds. The warm-up and randomized order help control
timing variation. This small margin does not establish a portable lead.

A separate descriptive calculation puts one batch of each case in a
basket and adds its method medians. AdaptiveMap totals 10.841 ms, a
fresh cache 11.354 ms, grouping 11.540 ms and direct mapping 26.704 ms.
This calculation was added after the run. It is a sum of separate medians
with a chosen workload mix. No single timed run processed that basket.
A different mix can favor a different method.

## What the cases exercise

| Case | Operation and input pattern |
| --- | --- |
| access-bits | Integer bit count on 128 runs of 48 identical access masks. Direct mapping was faster even with heavy repetition. |
| square-side | Integer square root on 4,093 distinct large inputs. There was no reuse available. |
| barcode-cycle | Weighted decimal check digits, cycling through 289 codes ten times. |
| encoded-tail | Base64 decoding of 3,200 distinct byte strings followed by 200 delayed repeats. |
| box-layout | Factor a box area into the closest integer side lengths. A skewed distribution of areas appears in records with separate identifiers. |
| wire-check | CRC32 of byte packets with different lengths, with some adjacent pairs repeated under distinct record IDs. |
| entities-common | Decode HTML entities. The 19 common strings carry the expensive work and 256 unique strings are cheap. |
| entities-rare | The same key frequency pattern, with the 256 unique strings carrying the expensive work. |
| small-ratios | Parse seven fractions from two unique strings. Grouping took 2.50 µs versus 3.29 µs adaptive. |
| wrapping-drift | Wrap paragraphs to a fixed width. Eight successive groups of 60 inputs use progressively smaller vocabularies. |
| address-burst | Pack IPv4 values as bytes. An all-unique middle stretch separates two disjoint pools of repeated keys. |

Strategy choices varied across identical inputs. For access masks, 15
trials selected direct execution and five selected reuse, saving between
62 and 6,016 calls. For the address burst, eight trials used direct and
12 used reuse, saving between 43 and 2,006 calls. The raw JSON includes
the selected strategy in every round. Across the 220 measured adaptive
batches, 189,006 of 573,380 possible evaluations were avoided.

## How the comparison works

Each method receives fresh input objects in identical order and starts
without any batch results. The script independently checks that the key
objects are distinct allocations even when they are equal. The operation
returns an immutable answer for a given canonical key.

- Direct calls `list(map(fn, items))`.
- Grouping takes the unique keys in order with `dict.fromkeys`, computes
  each value once and expands the answers in input order.
- Cache creates a fresh `functools.cache` wrapper over the operation.
- For the two explicit-key workloads, the original record includes
  metadata ignored by the operation. The factored alternative maps the
  key extractor and then the operation directly. Grouping and cache
  likewise receive the canonical operation. This is a strong alternative
  when the caller knows the operation can be decomposed that way.
- Adaptive creates an `AdaptiveMap` for the original function and passes
  the same key extractor on the projected workloads.

The run used Python 3.15.3 on an arm64 Mac. A shared-host launcher
limited concurrent jobs and lowered scheduling priority. For every case
there were two shuffled warm-ups, then 20 timed trials with randomized
rotations balanced across all execution positions. Times include method
setup, producing the entire result list and collecting call counts.
Input generation, output comparisons and separate counter audits are
outside the timer.

Each result was checked for values, order and types against the canonical
operation applied once to each position. The timed calls alone covered
920 batches and 2,403,740 output positions. A separate counting wrapper
checked each method's reported evaluations on every workload. Wrapping
can change cost estimates, so the timed calls use the original functions
and their reported counters. No failed output check was suppressed.

## Reproduce or inspect

Run from the repository root. The [frozen copy](frozen/speedups/adaptive.py) preserves the exact tested code even when the installable package changes. These commands keep
the recorded result untouched. Python's hash seed must be set before the
interpreter starts.

```sh
D=benchmarks/holdout2
export PYTHONPATH="$D/frozen"
export PYTHONHASHSEED=2601773
python3 -B "$D/audit.py" --source "$D/frozen/speedups/adaptive.py"
python3 -B "$D/sealed.py" --report "$D/result.json"
python3 -B "$D/sealed.py" --self-check
nice -n 12 python3 -B "$D/sealed.py" --frozen --json > rerun.json
python3 -B "$D/audit.py" --rerun rerun.json --source "$D/frozen/speedups/adaptive.py"
python3 -B "$D/sealed.py" --report rerun.json
python3 -B "$D/audit.py" --csv > recorded-timings.csv
```

The published [result.json](result.json) contains all measured nanosecond
timings, operation counts, strategies, execution orders, seeds, key
digests and summaries. [audit.py](audit.py) was added after the sealed
run. It checks the saved file identity, regenerates fixtures and order
from the sealed code, and recomputes statistics and call bounds without
loading AdaptiveMap. It can export one CSV row per method and trial.
Original outputs are checked during execution and discarded. The timing
file alone cannot reconstruct or independently verify those values.

Use the recorded Python version to match generator details. Hardware,
runtime versions and system load affect timings and can also affect
strategy choices. No timing threshold is a pass condition.

## Repeatability check

A [second run with the frozen source](replay.json) passed all 920 measured batch checks. Direct mapping again lost six of eleven comparisons. The adaptive method beat the best fixed alternative on zero of eleven. Its narrow barcode advantage in the first run did not repeat. The answer checks stayed the same, while elapsed-time decisions changed the number of calls avoided from 189,006 to 234,063 out of 573,380. Treat isolated small timing wins cautiously.

~~~sh
python3 -B benchmarks/holdout2/audit.py --rerun benchmarks/holdout2/replay.json --source benchmarks/holdout2/frozen/speedups/adaptive.py
~~~
