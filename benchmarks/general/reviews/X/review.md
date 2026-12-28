# How much does endpoint order matter?

**Verdict — niche optimization.** The endpoint proof holds under the stated
contract. On a new threshold dashboard, the method took only two scans for
64 distinct requests inside a constant region when both extremes came
first. Presenting the same values in ascending order required 64 scans.
The best case is real, but a long constant region alone is insufficient.

## Independent application and checks

An immutable version holds 256 events with integer delays in 0 through 511
and one of four service classes. Return a tuple of counts with delay at
most x, in fixed class order. As x increases every coordinate is
nondecreasing. Equal totals therefore imply identical counts throughout
the interval, including ties. A moving time window would break that proof.
For instance, three consecutive one-tick windows containing one event each
in classes A, B, A have equal totals and different middle contents.

Run `python3 -B independent.py`. A group-by-group oracle checks all replies
immediately and again after later requests and evaluator destruction. The
two-slot implementation uses exclusive upper bounds. I separately checked
the original engine against it on all 560 requests across seven streams.
Every reply and control counter matched. The executable is self-contained.

## Order and adverse inputs

For all 5,040 permutations of seven distinct values on one constant region,
only 240 orders needed two solves. Both extremes must appear first. With
the four-miss gate, 1,680 orders needed all seven solves, versus 64 without
the pause. The first four requests all miss exactly when each new value
is outside the previous range. That happens in 8 of the 24 relative orders
of those four values. The pause then hides the trial entry for the rest
of the stream. Total solves grew from 21,096 to 24,424 out of 35,280.
This enumeration also matched the original implementation.

| Input | Requests | Direct scans | Endpoint scans | Certificate scans | Index builds |
|---|---:|---:|---:|---:|---:|
| Extremes first, 192 through 255 | 64 | 64 | 2 | 1 | 1 |
| Same ticks ascending | 64 | 64 | 64 | 1 | 1 |
| Same ticks in modular stride 17 | 64 | 64 | 33 | 1 | 1 |
| Increasing across eight plateaus | 128 | 128 | 128 | 8 | 1 |
| One newly eligible event per request | 128 | 128 | 128 | 128 | 1 |
| Three versions in rotation | 96 | 96 | 96 | 96 | 3 |
| Sixteen versions queried once each | 16 | 16 | 16 | 16 | 16 |

## Improvement for solvers that expose comparisons

During a learning scan, start with [0, 512). Raise the lower bound to each
larger accepted delay. Lower the exclusive upper bound to each smaller
rejected delay. Every comparison is unchanged anywhere in the intersection.
A single observation now certifies the full plateau. The implementation
keeps the same two slots, promotion and pause rules. It needs no tag.
The check exhausts 512 ticks for each of three versions, including the
nearest values outside each computed interval.

This transfers to deterministic branching code when x enters only through
recorded comparisons against thresholds fixed by earlier branch outcomes.
The same comparisons force the same execution by induction. In general
the certified region can be smaller than the true constant region.
Output arithmetic involving x or unrecorded control dependencies would
invalidate the guarantee. The original tag method can work with an opaque
solver, an important advantage.

## Comparable costs

* All policies start cold. The shared input costs 256 event pairs per
  version. Direct and cached scans each inspect 256 events, initialize
  four counters, increment one per accepted event and copy four result
  fields. Each slot policy keeps at most two immutable replies. The replay
  also saves the output stream for checking, separate from policy storage.
* In ascending order, the endpoint method still inspected 16,384 events.
  Its 64 gates included 56 bypasses and eight trial probes. It performed
  seven occupied-slot and interval tests, eight tags folding 32 fields,
  16 matching attempts, one install and seven widenings. Each widening
  compares two bounds. The certificate inspected 256 events with 256
  extra comparisons and four bound changes. It used 64 gates, two trial
  probes, 63 occupied-slot and interval tests, one install and one swap.
* The independent prefix baseline builds a cumulative histogram lazily
  per version. Each build reads 256 events, zeros 2,048 counters, performs
  256 bin increments and 2,044 prefix additions, and copies 2,048 fields
  into 512 retained tuples. It replaces 512 temporary rows and installs
  one table. Each request uses one version lookup and one indexed load.
  It trades more memory for order-independent queries. Sixteen one-use
  versions consume 32,768 indexed fields with no event visits saved.
* When every request changes the answer, both slot policies still visit
  32,768 events. The certificate adds 4,096 bound comparisons and 428
  changes on the 16 active scans. Use direct evaluation for known
  one-shot versions. A small fixed domain with many queries favors
  considering the index. Certificate reuse pays only when avoided scans
  cover extra comparisons, update work and cache control. These counts
  are separate units, with no elapsed-time conclusion.

The alternatives use familiar cumulative histograms and sensitivity
analysis of comparison outcomes. No novelty claim is needed.
