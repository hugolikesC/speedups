# When to index overlapping ranges in an editable sequence

A pen faces east. Moving two units and then turning left puts it two units east of its starting point. Turning first puts it two units north. As a user adjusts a selection in a drawing script, how can the editor reuse part of the previous preview while preserving command order?

## A split that survives edits

Summarize a range by its displacement and net rotation. Rotate the next displacement by that angle before adding it, then add the rotations. Composition is associative. We can regroup commands as long as we keep their order and include every duplicate.

In `experiment.py`, setup packs up to 64 items per page in linear time. A binary search on cumulative page lengths finds the first page. The query combines page results from left to right. It scans pieces of one or two items directly and saves the result of a longer whole page on its first visit.

For a longer partial page, compare the first and last included positions in binary, counting from zero within the page. The highest differing bit identifies a boundary between them. A row of a disjoint sparse table stores summaries of suffixes ending just before this split and prefixes starting there. Extend the left side by prepending commands and the right by appending them. When both endpoints are covered, two lookups and one combination give the result for this page.

## When to build a row

Count one unit for reading an item or summary, combining two values or storing a summary. Scanning n items costs 2n − 1 units. A covered piece costs three. Each scan adds the difference, 2n − 4, to a counter for that split. Build when the previous credit covers the n stores needed for the current request. A 48-item scan earns 92 units, enough to index a later 47-item selection at the same split. Build only as far as requested.

Creating the row takes the same n − 1 combinations as scanning. Each later extension adds one combination per new item. Both sides already contain at least one item, so even with the final join, a query never uses more combinations than a flat scan. This bound excludes searches, allocation and cache maintenance.

## Observations from synthetic traces

Each trace started with 1,024 items. All three methods returned identical answers and final sequences. Across 256 distinct drawing selections and eight insertions at the front, a flat scan and a cache of complete pages each made 12,032 combinations. The online index made 363. A single row survived the shifts because its page contents stayed intact. The index also required 256 dictionary probes and rebuilt 144 page boundary entries.

For 128 inventory queries with 16 edits, the flat scan made 96,464 combinations, whole-page caching made 11,666 and the online method made 5,504. A text editor can use the same method. Its summaries count words and record whether the first and last characters belong to words. If two fragments meet inside a word, subtract one from their combined count.

An edit repacks boundary fragments, discards affected rows and rebuilds cumulative lengths across all pages. Each page can hold up to six summaries per item plus its whole result. In 64 cycles of two queries followed by an edit, every new row was discarded before reuse. The index and flat scan each made 5,952 combinations. The index added 3,968 summary stores. Frequent edits and cheap operations can favor scanning.

## Where it transfers

Use immutable values, a pure, exact associative operation and an identity for empty ranges. Ordinary floating-point addition can change under regrouping. Large summaries can make storage expensive.

Three programs in `trial.py` test a single movable split for stock levels under capacity limits, peak cumulative deviations in sensor readings and minimum routing costs through two production lines. A point correction invalidates only summaries containing the changed item. An adverse case pairs frequent corrections with short, scattered stock queries.
