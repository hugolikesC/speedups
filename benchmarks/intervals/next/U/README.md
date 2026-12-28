# Reusing interval folds as the active region moves

`candidate.make` accepts the reference class, items, scan, join, identity
and the width and state-count hints. It implements the four operations
`query`, `repeat`, `replace` and `clear` for trusted valid calls. It does
not instantiate the reference class. The caller supplies a pure scan with
the ordered split law, an associative join with a two-sided identity,
immutable inputs and results, and sequential use. No input validation or
reentry checks are included.

## Evidence for reuse

* **Whole stateless folds.** Build a balanced tree of width-sized leaves.
  For each changed leaf track the span covering all its edits. When two
  consecutive repairs in that leaf fit in a quarter of it, retain the
  summaries on either side of a small window. Repeated edits at exactly
  one position isolate just that item. An edit outside the window drops
  both flanks. Only ancestors of changed results need repair. If the
  callback returns the previous contribution object, its parent's input
  is unchanged. A different object always propagates, even if equivalent.
  Edits covering more than half of multiple leaves discard the tree for
  a direct scan. A subsequent sparse repair rebuilds it.
* **Stateless subranges.** Split complete pages at the boundary given by
  the highest differing bit of their page indices. The first miss at a
  boundary uses a direct scan. Later misses extend cached suffixes to
  its left and prefixes to its right only as far as needed. These pieces
  are adjacent and ordered. Scan unaligned fringes separately. Editing
  a page truncates every such list at its first dependent entry.
* **Stateful queries.** Key each full page by its actual incoming state.
  If an earlier edit changes the contribution but the state later rejoins
  the old trajectory, the remaining page results are still valid.
* **Repetitions.** Scan one item at its original offset once per reached
  state while resident. A repeated state proves that the intervening walk
  can be repeated. Pick the first state of that loop as a common starting
  point. Cache the suffix back to it from each rotation and all prefixes
  from it. A long request consists of an approach, whole turns and a
  final prefix, in that order. Different initial states can share powers
  and totals for identical numbers of whole turns. For a short walk ending
  before the common point, extend the local path only to the requested
  count. No contribution ever needs to be inverted or compared by value.

Replacements commit in order, skipping only identical objects. They retire
the edited positions' repetition records and keep exact query replies
outside the span of changes. The first nonempty batch copies the input
tuple to a list. Clear drops all summaries and locality history.

## Costs and limits

With B leaves, a whole tree uses O(B) entries. A single focused edit scans
the window and needs at most two flank joins plus O(log B) ancestor joins.
For P complete pages of size max(1, width divided by four rounded down),
stateless subranges can retain O(P log(P + 1)) entries. A warm split needs
at most three joins and two fringe scans. A page edit visits O(log(P + 1))
boundaries plus the cost to release discarded entries. Stateful queries
instead use width-sized pages and can visit every page on every miss.

For S states and count C, a cold repeated item takes at most min(S, C)
single-step scans and O(min(S, C) + log(C + 1)) joins. Powers are limited
to 63 levels per cycle. Each retained index has up to S transitions,
16 starting paths, 64 exact repeat replies and eight recent totals per
cycle. The index count is capped between one and 128 based on S. There
are at most 256 exact range replies and eight states per stateful page.
Eviction, changing locality and large immutable results can dominate.
These bounds count entries and callback work separately from result size.

## Reproduction

Run `python3 -B check.py /path/to/interval.py` with the trusted reference
file. Cells below are scan calls, items scanned and join calls, including
setup. The first three rows use an ordered first-item reduction.

| Work | Reference | Candidate |
|---|---:|---:|
| One cold fold of 2,048 items, width 64 | 1 / 2,048 / 0 | 32 / 2,048 / 31 |
| Same start plus 24 edits at each of two positions, folding after each | 80 / 7,104 / 266 | 82 / 2,348 / 125 |
| 128 moving windows across two regions | 283 / 10,872 / 666 | 364 / 5,880 / 484 |
| One repeat of 2^48 + 7 steps from each of 29 states on one cycle | 29 / 29 / 1,479 | 29 / 29 / 200 |

The cold fold exposes extra work. Even the moving windows make more scan
calls. A cheap bulk scanner, expensive joins, unique starts or broad edits
can favor a simpler evaluator. These counts give no elapsed-time result.
