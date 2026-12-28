# When does a skipped scan beat a page cache?

**Verdict — a niche optimization.** The original whole-query guard saves
row inspections against direct replay. An incremental page cache reads
fewer rows on every workload here. A more local proof cuts page rescans
on mixed edits at the price of maintaining substantially more metadata.
For a cheap transition such as station matching, the counts alone cannot
establish which implementation finishes first.

## Transfer to ordered timetables

Start at station 1. Read timetable pages in order and board every departure
from the current station, changing stations as indicated by the row.
A departure is an immutable (origin, destination, service code) tuple.
Return the full ordered tuple of boarded departures, preserving duplicates.
The first departure on a new page can depend on every earlier page.
Inserting an unrelated departure can move many later positions.

An edit supplies a page, local offset, deletion length and immutable
replacement rows. Page boundaries are part of the storage interface.
There is no free mapping from arbitrary flat positions to page offsets.
Pages can change size. The demo does no rebalancing, so its page costs
depend on actual page length.

* **Direct** scans every row using a single station comparison.
* **Global** specializes the forward query to a one-station mask. It
  stores selected ends and a sentinel with sparse Fenwick corrections,
  rejects edits crossing a selection, and pauses recording for six runs
  after two consecutive failures. Converting each tested position to a
  flat offset costs one length read per preceding page here. A separate
  length index could reduce this cost.
* **Pages** caches the current and one alternate transition per page.
  On an edit, discard that page's alternate, recompute the page, and
  follow changed entry states until the old state returns. Reuse an
  alternate when available. If the edited page emits the same tuple and
  has the same exit, keep the previous full answer. Otherwise concatenate
  the active fragments in order.
* **Patch** adds one saved state per cut to those transitions. Starting
  at the edit's entry state, compare the old and new slices' exact
  emissions and exit state. If equal, repair only the affected cuts and
  retain the entire reply. A point replacement needs just two steps and
  no cut writes on success. Fall back to Pages on failure. Skip the test
  if the combined slice lengths reach the old page length.

## Why the local proof works

The prefix is unchanged. Equality of emitted sequences preserves order
and multiplicity across the replacement. The same exit state followed
by the same suffix forces the same remaining computation. Internal states
can still differ, so future edits need refreshed cuts. Discarding the
edited page's alternate matters even on success, since its incoming
station might select a row ignored on the active path.

The reusable interface is a pure step from (state, row) to (state, event
or None), with immutable, exactly comparable states and events. All
information influencing the future must be in the state. Absolute offsets,
hidden side effects and an unbounded history carried as state invalidate
the proof or its cost model. Exposing restartable state is a stronger
requirement than a forward reader alone. The test also exercises a
running arithmetic calculation with silent operations and repeated prints.

## Cost model

Let N be the total rows, P the pages, L the edited page length and R the
answer length. Both page variants retain at most two runs per page and
their emitted fragments. Pages uses O(P) run metadata. Patch adds O(N+P)
cut states. Direct and Global both scan O(N+P) on replay. Global adds
one index entry per selection plus a sentinel and at most as many
correction cells. Its hit checks O(log(R+2)) index entries plus offset
conversion and inserted tags.

A patch test scans at most the removed and inserted rows. Repair can
move O(L) cut slots. On failure the edited page is scanned again. Both
page engines can visit P pages and rescan N rows if state never rejoins
and alternates miss. Building a new flat answer costs O(P+R). All
implementations pay for the same physical input splice and suffix movement
within a page. The comparison assumes constant-size states and rows.

## Deterministic evidence

Run `python3 -B independent.py` with Python 3.10+. Each trial starts with
24 pages of 64 rows. Seeds 17 and 43 choose positions without consulting
the route. Edits include insertions, deletions, reversals, identical
rewrites, service-code changes and replacements of up to two rows by
three. The check compares every full answer to direct replay, then
rechecks retained replies after releasing the engines.

All four methods inspect 1,536 rows at setup. The direct scan needs no
index. Global writes 91, 104, 486, 513, 769 and 769 entries respectively
in table order. Both page methods initialize 48 cache slots and copy the
initial answer once from fragments. Pages builds 24 run descriptors.
Patch builds those descriptors plus 1,560 cut states.

| Trial | Edits | Direct reads | Global reads | Pages reads | Patch reads | Global / page reply reuses | Flat entries joined by each page method |
|---|---:|---:|---:|---:|---:|---:|---:|
| 16 stations, seed 17 | 120 | 185074 | 27971 | 9400 | 2968 | 102 / 106 | 1239 |
| 16 stations, seed 43 | 120 | 185549 | 20284 | 8189 | 1422 | 107 / 111 | 884 |
| 3 stations, seed 17 | 120 | 184741 | 89299 | 7772 | 2585 | 62 / 86 | 16731 |
| 3 stations, seed 43 | 120 | 185469 | 125289 | 7797 | 3723 | 39 / 70 | 26024 |
| Alternating lanes | 36 | 55296 | 55296 | 3776 | 3848 | 0 / 0 | 27666 |
| Hot service code | 36 | 55296 | 55296 | 2304 | 2376 | 0 / 0 | 27648 |

Reads count every evaluated row, including inserted-tag tests and both
sides of local comparisons. Page reuse counts are identical for Pages
and Patch. The table excludes setup. Common input suffix slots moved
are 2363, 1489, 1830, 1944, 0 and 0 respectively.

The four mixed trials total 480 edits. The following costs cover edits
only, with the same definitions in all implementations.

| Method | Probes | Extra comparisons | Emissions | Index writes / retirements | Cache slot writes | Extra cut shifts |
|---|---:|---:|---:|---:|---:|---:|
| Direct | 11520 | 0 | 143782 | 0 / 0 | 0 | 0 |
| Global | 12566 | 0 | 73621 | 31500 / 32599 | 0 | 0 |
| Pages | 3191 | 5084 | 6211 | 515 / 501 | 585 | 0 |
| Patch | 3671 | 1275 | 2377 | 11658 / 10663 | 213 | 5216 |

Probes count logical page accesses, prefix-length reads, guard and
correction lookups. Extra comparisons cover state and event equality
outside the row test. Emissions include temporary local checks. Index
entries are run descriptors, state slots, trace entries or correction
cells, including temporaries. Retirements include overwrites. These are
logical counts with different costs. The script also reports maximum
retained index entries between edits and final fragment sizes. It excludes
allocator details, test assertions and the harness's saved answer history.

## Decision and counterexamples

Including initial scans, the mixed trials required 746,977 direct row
inspections, 268,987 with Global, 39,302 with Pages and 16,842 with
Patch. Patch saved 22,460 inspections against Pages but required 6,240
extra setup writes, 11,143 extra update writes, 10,162 extra retirements
and 5,216 cut shifts. Both joined 44,878 answer entries on updates.
The local test is worthwhile only if avoided transitions, emissions and
comparisons outweigh that maintenance. The largest mixed trial peaks
were 2,461 retained index entries for Patch and 37 for Pages, excluding
the shared slot count and output fragments. Prefer Pages for cheap steps
or tight memory. Consider Patch for costly pure steps and mostly invisible
edits.

In the alternating family the first destination switches between two
lanes that never rejoin. After the first switch, alternate cached entries
cover the unchanged pages. In the hot-code family the first selected
service code changes but the destination stays fixed. State equality
alone would return stale output. Both families defeat the whole-query
guard on every edit. Patch pays for two extra row checks per edit and
still has to rebuild the changed page and full answer.

This combines familiar incremental recomputation, finite-state transition
caching, memoization and prefix sums. The tests establish exact results
on these inputs and count work. They establish neither novelty nor
elapsed-time gains.
