# Editing a guide and refreshing a departure board

`cases(seed)` yields two independent tasks built from invented text and local pseudorandom choices. Each tuple contains a name, an evaluator, the initial dictionary and a materialized list of edits and requests. Apply each whole edit before evaluating that frame. A value of `None` in an edit deletes the key.

## Guide search index

`m-guide-index` rebuilds the search preview for 14 walks across 19 frames, or 266 requests. Editors reroute walks, share notices, change titles and withdraw and restore pages. A body line starting with `@` inserts a named notice once. A missing notice contributes no words. A missing body returns `None`, so a withdrawn page stops reading its title and notices.

Each result lists terms in lexical order with zero-based word positions across the title and expanded body. Tokenization uses case folding, whitespace and a small set of punctuation marks. This is a per-page index with one level of inclusion. It omits ranking and corpus-wide merging.

## Departure display

`m-departure-display` formats 48 rows every half minute for 48 frames, or 2,304 requests. Every minute the timetable moves forward two trips. Intervening updates change estimates, cancel a service and remove a prediction. A numeric prediction reads the shared clock. A cancellation or missing estimate bypasses it. Resizing the display can introduce or remove a read of the destination abbreviation.

Each line reserves space for a route and right-aligned status. A name that still overflows ends in `~`. The generated display text is ASCII. Width counts characters and the feed supplies timetable order.

## Checks

Run with Python 3.10 or newer and the standard library.

~~~sh
python3 -B check.py
python3 -B check.py --time
~~~

The checks independently reconstruct outputs and read sets, exercise repeated and missing references and verify same-seed replay. The optional timer measures only direct execution, including state setup, edits and all output lists. Five measured runs follow two warmups. On CPython 3.15.3 the three local seeds gave median stream times of 2.15–2.26 ms for the guide and 1.96–2.06 ms for the board. These are workload sizing checks.
