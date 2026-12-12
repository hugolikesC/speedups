# Cache telemetry as complete JSON reports

A monitoring service publishes a full snapshot once a second. Each cache
contributes its configured capacity and resident bytes, errors and hits per
second, p50, p95 and p99 latency in microseconds, requests per second, and
a health state. The order just given is also the sorted order within a node.

`stream.cases(seed)` returns two synthetic feeds. Each contains a tuple of
labels, 120 complete value tuples in a list, and a writer factory. Construct
the writer with `factory(names)` and call `writer.encode(values)` for each
snapshot. Replies are immutable ASCII bytes containing a compact JSON array
of label and value pairs with one trailing line feed.

## Two sampling patterns

**Edge scrapes** refresh all 24 nodes every second. An upstream slowdown
raises errors and tail latencies for part of the pool. Two caches are
cleared later and warm up as their occupancy recovers. The numeric status
code is 0 for healthy, 1 for warming and 2 for degraded.

**Branch dashboard** starts with all 12 nodes and refreshes one pair every
two seconds. Each node reports its most recent one-second sample every
twelve seconds. Other polls show the last reported values. The board
uses text states and distinguishes a quiet cache with no requests from a
missing sample. During an outage even the second poll of the affected
pair repeats the previous report.

For active samples the generator builds a five-point distribution of hit,
miss and timeout durations. Each percentile is the first duration reaching
the rounded-up target rank. A node is degraded if errors exceed 1% of
requests or p99 exceeds 80 ms. Otherwise a node less than half full is
warming. The slowdown affects both degradation signals in these feeds.

## Writer contracts

Both writers sort distinct labels by their original Python strings before
JSON escaping. They build the permutation once if the caller supplies
unsorted labels. Each literal percent sign in an escaped label is doubled
for the bytes format. Field values remain separate arguments.

* `CounterWriter` accepts a matching tuple of plain integers. Its layout
  contains the entire report with one `%d` per field. A single formatting
  operation supplies the decimal tokens without going through a float.
* `DashboardWriter` expects complete groups of nine after sorting. Within
  each group the last field is a string. The other eight fields are plain
  integers with exactly three supported patterns. An active record has all
  eight. An idle record has `None` for all three percentiles. A missing
  record has `None` for every numeric field except capacity. The string
  is JSON-quoted before substitution. The layouts supply literal `null`
  for absent measurements.

The integer range is −10¹⁸ to 10¹⁸ inclusive, excluding booleans. Labels
and text values may have up to 2,048 Unicode code points. The writers rely
on these schemas and do not validate incoming records.

The dashboard keeps the previous snapshot and reply plus the last record
and encoded fragment for each node. Equal tuples can return the previous
bytes. Otherwise it checks each record by value, replaces changed fragments
and joins all fragments. This saves formatting work when updates are local
but needs three layouts per node and still copies a full reply on changes.

## Verification

Run `python3 -B -bb check.py` with standard-library Python 3.10 or later.
It compares every reply to a fresh sorted JSON dump, repeats with a new
writer, and checks counters, quantiles and reporting intervals. Additional
tests cover integer limits, unsorted keys, literal format directives,
control characters, lone surrogates, colliding JSON escapes and transitions
among all three dashboard record types.

| Feed | Seed | Labels | Bytes in 120 replies | Changed fields over 119 updates | Unchanged replies |
| --- | ---: | ---: | ---: | ---: | ---: |
| Edge | 1 | 216 | 852,784 | 19,730 | 0 |
| Edge | 2 | 216 | 852,728 | 19,738 | 0 |
| Branch | 1 | 108 | 448,548 | 690 | 61 |
| Branch | 2 | 108 | 448,464 | 689 | 61 |

These counts describe the data. They do not establish a timing advantage.
