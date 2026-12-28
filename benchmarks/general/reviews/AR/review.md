# Review of bounded ordered selection

**Verdict — useful niche result.** The two-touch selector works well for a
few repeated, sparse labels in a stable, already aligned column. I reproduced
8,190 versus 131,072 direct label tests on its sparse trace and 114,686
versus 393,216 on its mixed trace. The evidence supports those counts.
One extra matching row can erase nearly all the savings.

## Independent comparison

Every query selects one integer from an immutable 4,096-row tuple and
visits each qualifying ordinal in order with current payloads. All methods
start empty. The table counts explicit scan comparisons including discovery.
Visits and output elements are per method. A direct loop is the oracle.
The reviewed selector learns endpoints and count on first touch and may
buy interior positions on second touch. The independent **Capped** baseline
keeps four LRU records and starts recording up to 16 interior positions on
first touch. Overflow discards those positions and keeps the span.
**Runs** adds the bounded encoding below to Capped.

| Input | Queries | Visits | Direct | Reviewed | Capped | Runs |
|---|---:|---:|---:|---:|---:|---:|
| Regular channels | 32 | 4096 | 131072 | 130148 | 130148 | 32636 |
| Four missing frames per selected channel | 32 | 3968 | 131072 | 130148 | 130148 | 32636 |
| Eight late gaps per selected channel | 32 | 3840 | 131072 | 130148 | 130148 | 130148 |
| 18 matches | 24 | 432 | 98304 | 8190 | 4096 | 4096 |
| 19 matches | 24 | 456 | 98304 | 98258 | 98258 | 8190 |
| Hot label with singleton noise | 42 | 81 | 172032 | 139262 | 167936 | 167936 |
| Singletons only | 32 | 32 | 131072 | 131072 | 131072 | 131072 |

The 18- and 19-match columns have identical first and last hits at 0 and
4095. Adding the row at 3400 makes 17 interior hits. The reviewed policy
then rescans all 4094 interior rows on every repeat, saving only 46 tests
in 24 queries. With 18 hits, Capped saves the second scan by paying for
16 writes up front. The reviewed selector protects promoted records from
singletons. In the noise trace, four new labels separate returns to one
hot label. The reviewed method has 33 misses and 24 evictions against
41 misses and 37 evictions for Capped. It also permits eight additional
probationary records. With singletons alone all caches add maintenance
and the bounded ones save no comparisons.

## New application and stronger controls

Interleaved sensor readings arrive in 128 frames of 32 channels. Four
channels are repeatedly selected under changing calibration. Missing
readings retain their slot with label -1. There are two important controls.

* A full inverted index builds once with 4096 row dictionary lookups,
  4096 ordinal writes and 32 or 33 list creations on the channel traces.
  Each query adds one lookup and one ordinal read per output. Clearing
  releases all 4096 postings. The same strategy creates 4092 lists on
  the noise trace. Its storage grows with the column.
* With a proposed 32-slot layout, validate each label against its position
  modulo 32 and check exceptions against -1. This took 4096, 4112 and
  4128 setup comparisons respectively plus 4096 candidate tests in each
  trace. The control verifies every selected position against direct
  selection. Prefer that simple rule when the layout is available.

## Improvement and cost

On the first repeat of an oversized gapped record, Runs attempts compression
during the already necessary interior scan. The first gap fixes stride d.
Each different gap ends a run and starts another. Store d, the first run's
end, then each subsequent start and end. The first hit starts the first
run. The final hit is always emitted separately. Every encoded run advances
by d between checked endpoints, so decoding in order yields exactly the
visited rows. The eighth break would require a ninth run. Discard the
partial code, finish the normal scan and decline retries until eviction.

For the channel traces all three bounded methods learn four records in
16,384 initial comparisons, updating 512, 496 or 480 matches respectively.
The reviewed selector performs 32 active probes, eight recent probes, four
promotions, 24 recency refreshes and four final releases. It declines all
four builds. Capped and Runs each perform 32 LRU probes, four admissions,
28 refreshes and four releases. Each method checks tuple identity on every
call. A new column invalidates all prior records.

| Runs costs | Gap comparisons | Integer writes and eventual frees each | Integer reads | Peak stored integers |
|---|---:|---:|---:|---:|
| Regular | 500 | 72 | 48 | 16 |
| Four missing | 484 | 104 | 240 | 40 |
| Eight late gaps | 448 | 124 | 0 | 16 |
| 19 matches | 16 | 18 | 44 | 16 |

These posting counts include failed work and exclude span headers, lists
and the shared column. On each channel trace Capped writes and discards
64 integers. Runs includes these same writes. With four missing frames
it buys four ten-integer codes and avoids 97,512 later scan comparisons.
Eight late gaps waste four attempts and all 448 gap comparisons. The
posting budget stays at 64 integers across the four records.

Compression pays only if later skipped scans cover gap tests, writes,
releases, decoding and range setup. With W interior slots, J stored
integers and h later hits, compare hW label tests against hJ posting
reads plus run iteration and the one-time work above. Visitors still run
every time. Dictionary operations, comparisons and allocation costs are
different units. No elapsed-time conclusion follows. Use direct selection
for one pass or changing columns.

## Replay

Run `python3 -B independent.py` for the standalone methods. To include the
inspected implementation, pass its selector to `main` using a trusted copy
of the reviewed module.

```sh
python3 -B -c 'from runpy import run_path; from independent import main; main(run_path("experiment.py")["Selector"])'
```

The comparison passed 3,577 queries per implementation, including 3,359
boundary queries. Tests cover all subsets of eight stride breaks, tuple
replacement, equal copies, repeated values, missing results, order and
evictions. All trace answers and a sample of boundary replies were checked
again after cache clearing and engine release. Logical posting writes
and releases balanced in every run.
