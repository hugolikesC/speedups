# Testing shared scans across several window widths

**Verdict — a niche improvement.** The single-width approach loses its
scan advantage against a prefix table built once for an entire queue.
A narrower opportunity remains when every requested window covers most
of the bins. In the long-window case both implementations read 16,219
events once. Sharing just the needed boundaries reduces 2,048 interval
calls to 63 and 2,049 prefix entries to 64, with 87 identical answers.

## Transfer to inventory accounting

Each warehouse receipt or shipment changes stock by a signed integer.
The queue asks for every rolling net change for several calendar widths,
in the submitted width order, then in ascending start order. A snapshot
has N signed bytes and a nondecreasing tuple of n+1 day boundaries from
0 to N. Empty days and repeated widths are legal. Each width from 1 to n
gets a separate list. The inputs already exist. Building boundaries from
ordered transactions would cost O(N+n) work and n+1 offsets for all methods.

The reusable routine needs a pure exact integer score additive across cuts
on one fixed snapshot. Only answer values and order are observable. It
cannot combine different keys, mutable snapshots or arbitrary alignments.
Here each call sums a signed memoryview slice without copying events.

For m widths let a be the minimum, h = n+1−a and Q the total reply count.
All start indices are below h and all end indices are at least a. The
width a uses **every** index in those two sets. If a > h, omit exactly
a−h interior boundaries, counting their entire span as one gap. An end
originally at i+w is now at i+w−(a−h). No start moves. Otherwise retain
all boundaries. Subtracting the two prefixes gives each answer exactly.
This extends ordinary prefix sums and shared scans. It requires no sorting
or per-reply dictionary.

## Work and counterexamples

Each table entry gives interval calls / events visited. The prior method
runs independently for each width with its illustrative budget of 256.
Dense builds all day prefixes once. Shared forces the new boundary plan.
The last column includes shortcuts.

| Family and seed | n / Q | Direct | Prior | Dense | Shared | Selected |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Long 37 | 2048 / 87 | 87 / 1395510 | 168 / 97314 | 2048 / 16219 | 63 / 16219 | 63 / 16219 |
| Mixed 83 | 128 / 318 | 318 / 307193 | 418 / 50276 | 128 / 4056 | 128 / 4056 | 128 / 4056 |
| Sparse 149 | 512 / 40 | 40 / 268 | 35 / 233 | 512 / 7 | 65 / 7 | 0 / 7 |
| One-day 211 | 256 / 256 | 256 / 384 | 256 / 384 | 256 / 384 | 256 / 384 | 256 / 384 |
| Concentrated 277 | 512 / 73 | 73 / 292584 | 4 / 16032 | 512 / 4008 | 65 / 4008 | 1 / 4008 |

- Shared spends m−1 comparisons finding a. Put P = min(n, 2h−1).
  It makes P sum calls, performs P further prefix additions and Q
  subtractions, and stores P+1 prefix entries. Trimming slices h extra
  boundary references. Dense uses n in place of P without discovery or
  trimming. Mixed widths force P = n, so discovery is pure overhead.
  Savings require avoided calls, additions and storage to cover discovery
  and handling the two boundary sequences.
- A second optimized competitor, `records`, builds N+1 event prefixes
  with N additions, zero interval calls, 2Q indexed reads and Q
  subtractions. In table order its endpoint reads are 174, 636, 80, 512
  and 146. For sparse input it needs only 8 prefix entries against 66
  for forced sharing. The optional inventory policy picks this competitor
  when N ≤ P. This is a storage heuristic. Indexed reads can be expensive
  when Q is large. An existing event index would further favor this path.
- A lone width 1 or n goes direct. Forced sharing on the one-day case adds
  256 additions and 256 subtractions without avoiding a single event visit.
  For coincident starts and coincident ends, two endpoint comparisons
  suffice to share one sum across all widths, even repeated ones.
- All methods write Q replies in m lists. Direct, dense, shared and
  records slice Q tail references in total, with at most h live at once.
  The prior method makes m constant-work decisions, using one prefix
  addition per merged gap and one subtraction per merged reply. These
  counts are 167 / 86 for long and 298 / 198 for mixed, zero otherwise.
  All prefix tables are local to the batch. There is no persistent cache.

Run `python3 -B independent.py` on CPython 3.10 or newer. An optional
argument names the prior experiment module for the comparison column.
The checks compare complete nested results, retain replies across later
work and input release, and exhaust 3,318 ordered width pairs and bin
layouts on three signed events. Counts describe work only. No elapsed
time or general runtime speedup was inferred.
