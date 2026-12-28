# Rebuilding only the output pages affected by a catalog edit

Imagine a print preview with a shared palette. Each pixel stores the ID of a swatch. A conversion pipeline turns that swatch into four ink levels. Suppose a designer edits one swatch and rounding leaves three levels unchanged. Only one printing plate needs new data, and only on pages that use the swatch. The preview can still return a complete image after every edit.

## Finding exactly what changed

The input is a fixed sequence of pages. Each position holds a one-byte ID for one of at most 256 source records. The pipeline must always give the same result for a given record, with one byte per output field and no side effects. If position, neighbors or mutable settings affect a result, the ID and update feed must capture those dependencies.

At setup, scan each page and collect its distinct IDs. Give each ID a bit mask with one bit per page and set the corresponding bits. Run the conversion once for each ID in use. Store the results in a 256-byte lookup table for each field. Translating a page of IDs through one table produces the field values in their original order.

The caller supplies one complete replacement per updated ID in each batch. Convert each affected ID in use once and compare the results with its table entries. For each changed byte, combine the ID's page mask with the pending mask for that field using bitwise OR. After applying the entire batch, translate each marked page once per field. Reuse all other immutable pages so that saved snapshots remain valid.

Every marked page contains a position whose output byte changed. A second ID cannot overwrite that position. Conversely, every changed position has an ID whose mask marks its page. This proves the page selection is exact, even when different IDs produce identical results.

## What the demonstration counted

With seed 1, the three synthetic workloads in `experiment.py` convert palette colors to ink levels, classify packages from dimensions and mass, and derive paid time and flags from shift templates. Each has 128 sources, 32 pages of 128 positions and four output fields. Each starts with a full snapshot, then replaces 30 records across 24 batches.

The packed baseline also converts each replacement once. It rebuilds every page of a field when any entry in that field changes. Across all 72 batches it emitted 995,328 bytes of new output. The indexed version emitted 211,840 bytes for the same ordered snapshots. Both delivered 409,600 logical bytes per workload, including the initial snapshot.

A second baseline stores the offsets of every occurrence and patches a writable copy before freezing each affected page. It matched the indexed output volume. Per workload, it kept 4,096 offset bytes and 16,384 writable bytes. The page masks took 512 bytes. All three methods kept 1,024 bytes of lookup tables.

Including setup, the counts of explicit buffer writes were 1,049,384 bytes for the packed baseline, 341,045 for the offset lists and 271,406 for the masks. These counts include table updates, index construction, mask copies and staging where applicable. They exclude interpreter overhead, allocation and reference traffic.

## Where reuse ends

The index needs a full scan and must be rebuilt when the ID layout changes. Each source lookup copies four mask bytes in these examples, and even one changed page requires a new tuple of page references for its field. If every page contains every ID, the masks skip nothing. Flattening each reply into fresh arrays also gives up page sharing.

The programs in `trial.py` test a related idea. Packing bounded totals into separate digits of an integer lets one source edit update many rows at once. They blend lamp colors across a thumbnail, update assembly weights after component substitutions and flag log windows by counting events in enabled categories. A fourth case repeatedly reclassifies a large catalog for a short log, testing whether building an index is justified.
