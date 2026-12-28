# Reuse ordered outputs with one generation of change masks

A document preview, a drawing and an invoicing batch can all revisit the
same rows after a few edits. An edit in every page defeats whole-page reuse.
Carry the changed **positions** with each page and verify their parent before
using them. Keep just the preceding completed job.

## Contract and method

Use `load(tuple_of_rows, build)` and `revise(snapshot, writes, build)` as the
only snapshot constructors. Writes are ordered pairs of a valid absolute
index and a row. Use a fresh `Program(transform, options)` on every semantic
change. All rows, options and results are deeply immutable. The transform is
a deterministic, total, side-effect-free function of position, row and
options only. It cannot read changing globals or other rows. Calls are
sequential. A reply is an immutable tuple of tuples of at most 32 answers,
in source order. Value and order matter. Object freshness does not.

* Each page owns a fresh object as its stamp. Editing copies a touched page
  once into a list. Each write sets or clears one bit by comparing **identity
  with the original row**. Restoring the original reference undoes the mark.
  Freeze changed pages with a fresh stamp, their parent's stamp and the
  final mask. Stamps have no links back to pages. A live stamp cannot be
  confused with a later one through numeric version reuse.
* On first use or a different program object or length, compute directly.
  With the same program and snapshot, return the saved reply. Otherwise
  visit aligned pages. Share identical pages' answers. A new page whose
  parent stamp matches the previous page can supply its mask directly.
* On a gap, fork, undo or unrelated load, compare aligned row identities.
  Stop after more than half differ. Rebuild a page over this threshold.
  Otherwise share an unchanged answer page or patch a copy at the marked
  positions. The threshold is a fixed choice to avoid dense copy-and-patch
  work. No estimates from later jobs are used.

A missing bit certifies the same row object at the same position under the
same program. All other answers are recomputed. This proves correctness by
induction, including the truncated scan, which can only trigger a full page.
Equal values in fresh objects can cause extra work. Inputs from outside the
trusted constructors must go through `load`.

## Failure witness and bound

Start with (1, 2). Two sibling edits give (3, 2) and (1, 4). Applying the
second edit mask to the first result gives **(3, 4)** for the identity map.
Both have the same generation number. Two rows suffice for a nonempty
patch to miss a different stale slot. The parent test catches the fork.
Checking a global revision alone would also discard reusable pages after
an unrelated edit. The proof here is local to each page.

For fixed program and length, let M count changed row identities at the same
positions relative to the previous job. On first use, program change or
length change set M = N, the current row count. Let F count actual calls.

**M ≤ F ≤ min(N, 31M/16).** A page of b rows with m changes costs m calls
when 2m ≤ b, otherwise b. In the latter case b/m ≤ b/(floor(b/2)+1).
For b from 1 through 32 this is largest at 31/16. A 31-row tail with 16
changes attains it. The demo deliberately changes 17 of every 32 rows in
one job, spending 480 calls beyond M. The bound concerns calls, regardless
of their individual cost. M need not be a lower bound for value-based
memoization.

With P pages, a same-snapshot hit costs O(1). A different snapshot costs
O(P + S + 32M) plus transforms, where S ≤ N is the fallback probe count.
Even M = 0 can require N probes on a fresh table of the same references.
Without trusted change information, a missed position could be the only
one with a new answer. Output repair copies at most 64M references. A
consumer demanding a fresh flat tuple pays another N output slots per job.

Loading takes O(N) work. A batch of U writes touching D pages costs
O(P + U + 32D), including the table, temporary masks and page copies.
The previous input, output and program stay live, O(N) slots plus payloads.
Each page adds a stamp, parent token reference and bounded mask. Saved
replies held by the caller have their own lifetime. No history is required.

## Differential replay

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory.
The demo compares every output against a full map on the same snapshots.
It exercises text rendering, integer drawing bounds and taxed order totals.
Each uses 10 successive jobs of 1,024 rows. Counts below are **per application**.

| Job | Direct calls | Reuse calls |
|---|---:|---:|
| First use | 1,024 | 1,024 |
| Exact repeat | 1,024 | 0 |
| Four nearby edits | 1,024 | 4 |
| One edit per page | 1,024 | 32 |
| Write then restore | 1,024 | 0 |
| Skipped revision | 1,024 | 2 |
| Sibling branch | 1,024 | 3 |
| Option change | 1,024 | 1,024 |
| Dense edit | 1,024 | 1,024 |
| Fresh rows | 1,024 | 1,024 |
| Total | 10,240 | 4,137 |

A page-only rule rebuilding each changed page would use 2 cold jobs ×
1,024 + 99 changed pages × 32 = 5,216 calls. On the striped edit alone
it would use all 1,024. The two-level rule still copies 2,048 answer
references in that job.

* Source production for both runs uses 2 loads, 585 point writes, 704
  logical table slots initialized or copied, 6,432 row references copied
  and 132 new page stamps. A plain producer could omit tags, one identity
  test and mask update per write, and mask storage for 7 × 32 pages.
* Direct builds 320 answer pages and 320 outer tuple entries. Reuse has
  2 cold jobs, 2 snapshot hits, 192 page tests, 99 parent tests and 608
  row probes across 34 fallback scans. It builds 128 full pages and
  repairs 35 with 41 patches and 2,240 reference copies (list then tuple).
  It creates 256 outer tuple entries. Counters track logical operations,
  excluding the differential oracle and test fixtures.

Break-even requires the cost of 6,103 avoided transforms and avoided
allocation to exceed the extra producer bookkeeping, retention, checks,
copies and patch work. Locally, repairing m of b rows saves b−m calls
against 2b copies and m mask extractions and replacements. An expensive
callback may justify patching above half. For cheap maps, one-off jobs,
continual option changes or fresh objects, choose `direct` up front.
No wall-clock inference follows from the counts.

The underlying ideas are familiar from persistent vectors, copy-on-write
pages, dirty bitmaps and incremental computation. The experiment combines
them with a one-generation validity check and a bounded local fallback.
No novelty claim is made.
