# Reusing results from live rows when a cache is full

A dashboard displays 96 gauges with individual levels and a shared switch to reverse them. Drawing one gauge starts with 128 gray pixels. Five stages add a border, adjust brightness, dither the image, pack the bits and add a header. A cache keyed by the gray pixels still has to draw them on every lookup. A key made from the level and the switch lets the program look for the finished image before drawing a single pixel.

When the cache has no room for an image, the requesting row still holds it. A directory can map the compact key to that row. Another row can then borrow the same image. The same idea applies to formatting return notices by language and duration or turning hourly demand into staffing schedules.

## What makes a row safe to reuse

Each job reads a fixed pair of integer sources. A selector turns the pair into a compact code. For the gauge, double the level and add one if the image is reversed. The code must determine the entire calculation. The selector, preparation and all stages must be deterministic, have no side effects and succeed on valid inputs. Results are immutable bytes, and callers must accept shared values. Changing a hidden setting such as the brightness curve requires a fresh run.

At startup, build a list of dependent jobs for each source and evaluate the initial rows. Apply each batch of edits in order, then revisit each affected job once. An unchanged code leaves its result valid. A changed code triggers a lookup. Keep the code beside the result in every row.

On a cache miss, look for a row link before recomputing. Suppose a link for code 3 points to row six. If that row has since changed to code 4, discard the link and recompute. If its stored code is still 3, the result is safe to borrow. This holds even if the row awaits an update, because its old code and result still belong together.

## What the cache keeps

The example allows 17 cached results of at most 512 bytes each and 17 links to rows. A cache hit marks the entry. To make room, inspect only the oldest entry. Replace it if unmarked. Otherwise clear its mark, move it to the back and record a link to the incoming result in its row. Drop the oldest link if necessary. A stale link signals repeat demand, so a recomputed result can displace a marked entry. After 34 consecutive misses, admissions pause for up to 34 more misses. A hit ends the pause.

## Counting the work

In the synthetic test in `experiment.py`, two gauges change per batch for 48 batches. Every 17 changes, the edits switch between two sets of 17 codes. Including the initial display, each method returns 4,704 row results. Full recomputation makes 4,704 preparations. Tracking dependencies alone makes 192. A 17-slot least recently used (LRU) cache makes 192 when keyed by pixels and 113 when keyed by code. All caches start empty.

The method with row links makes 34 preparations, 17 at startup and 17 during edits, for 170 stage calls. A 34-slot LRU cache and a directory of 34 row numbers each match this count.

The method builds 192 dependency edges, visits 96 during updates, probes the cache 192 times and borrows 34 results in 50 link checks. Every display still needs a fresh list of 96 references. The cache limit excludes these lists, current rows and index storage.

In a synthetic run of 4,704 return notices, 34 distinct requests precede a recurring group. Pausing raises preparations from 51 to 85 by missing chances to cache that group. The 17-slot LRU cache makes 51. These counts depend on the edit sequence. Cheap transformations may cost less than maintaining the index.

## Editing the rules

In `trial.py`, each rule maps one byte to another. Three programs remap shortcut keys, adjust stock in bins within fixed limits and toggle style flags on illustration layers. They reuse the composed maps on either side of an edited rule. The adverse case jumps between distant shortcut rules to test a fallback tree of composed maps.
