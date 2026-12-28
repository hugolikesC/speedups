# Requoting print runs after a book edit

A publisher is revising a series of books while considering several print quantities per title. Changing a book from 255 to 256 pages changes every ticket for that book. The press still needs sixteen folded sections per copy. At 257 pages it needs seventeen.

## Tickets and orders

Each positive integer ticket packs the copy count in the upper bits and the page count minus one in the low twelve bits. The domain is 1 to 65,535 copies and 1 to 4,096 interior pages. Each ticket is a separate quote on one paper stock. A frame lists all current tickets in the requested order. Edits replace tickets directly, so the field list and field changes are empty.

One press sheet makes one 16-page section, including blank pages at the end. For `c` copies and `f = ceil(pages / 16)` sections, `score` counts the following sheets.

* `c * f` for the run
* `32 * f` for press setup
* `ceil(c * f / 40)` for spoilage, pooled across the run

`post` rounds this total up to whole 500-sheet reams. At 456 copies, a single section needs exactly 500 sheets. One more copy raises the order to two reams. The answer contains every quote in order, including duplicates.

The ordinary stream revises one title at a time, periodically changes the shared introduction for the whole series and occasionally replaces a title's demand estimates. The adverse stream quotes fresh books in small groups of quantity options. Both use the same press rules.

## Two exact reductions

Shifting the ticket right by four yields `256 * c + f - 1`. This key preserves both quantities that determine the answer. The press ignores the precise number of blank pages within the final section.

Let `N = f * (41 * c + 1280)`. The sheet count is `ceil(N / 40)`. An integer order of `r` reams is sufficient exactly when `500 * r >= ceil(N / 40)`. The left side is an integer, so this is equivalent to `20000 * r >= N`. The smallest order is therefore `(N + 19999) // 20000`. This calculation uses integer arithmetic throughout.

The specialist starts with an empty per-call cache. It compares the full ordered key tuple with the previous retained tuple. An exact match reuses the immutable answer row. Otherwise it looks up each key, computing the combined formula on a miss.

Before constructing a tuple on later frames, it checks the first, middle and last tickets against the preceding frame. If all three keys differ, it streams the formula directly and clears the previous tuple. The probes only select a method. They never certify equality. Reordering a familiar list can bypass useful caching. Three stable positions can also send an otherwise fresh list through the cache.

## Scope and checks

With `T` tickets, maximum frame length `m` and `d` distinct cached keys, the specialist uses expected `O(T)` work and `O(m + d)` extra storage beyond replies. It still reads every ticket. Reuse saves arithmetic and can avoid rebuilding entire answer tuples. The first frame pays for cache construction even on unrelated quotes.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare full replies with fresh evaluation and cover every legal page count, including an edit that leaves all three probes unchanged.

| Stream | Seed | Tickets | Distinct tickets | Distinct keys | Equal adjacent key rows out of 31 |
|---|---|---|---|---|---|
| Ordinary | 1 | 5,006 | 1,396 | 363 | 22 |
| Ordinary | 2 | 5,178 | 1,264 | 339 | 21 |
| Adverse | 1 | 5,297 | 5,297 | 5,277 | 0 |
| Adverse | 2 | 5,157 | 5,157 | 5,148 | 0 |

These counts describe opportunities for reuse. Actual cache misses also depend on the probes.

A general runtime could accept a pure key function with a guarantee that equal keys give equal final values, then compare whole ordered key sequences and cache individual misses. Samples alone cannot establish this guarantee for an opaque function. Carton quotes and storage allocation by fixed-size pages have similar rounding rules. The guarantee needs revisiting if a press can print partial sections, if the quote includes ink per printed page, or if another input can change the result.
