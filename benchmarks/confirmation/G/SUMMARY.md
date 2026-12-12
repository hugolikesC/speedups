# How much repeated work is hiding in an import?

A product catalogue can have a different code on every row and still ask the same question thousands of times. The answer depends on what the importer keeps. In one batch here, 1,280 different product records use only 48 department labels. In another, every order number must survive the import. A shortcut that drops identifiers works in the first setting and corrupts the second.

To count exact repeats, subtract the number of distinct rows from the total. A useful key guarantees equal answers for equal keys. Subtract the distinct key count from the distinct row count to see how many more calls it could save. Finding equal results across different keys may take real work.

## Four kinds of input

### Departments

Each product code is followed by a tab and a department path. The function needs only that path, so two records with the same text after the tab always have the same answer. It normalizes Unicode, folds case and collapses whitespace. A fullwidth slash becomes a path separator and a decomposed accent becomes part of a single letter. Three spellings of each of 16 paths give 48 keys. The sample includes all 48 raw spellings. One evaluation per key could skip 1,232 calls. Getting down to 16 would require recognizing that different strings mean the same thing.

### Cartons

A packing station sees the same carton designs again and again. Each CSV record begins with a quoted stock description containing a comma. The three remaining fields give side lengths in millimetres. The importer returns the material, volume and surface area of a closed rectangular box. The sample has 96 distinct rows among 1,536 packages. Comparing entire records is sufficient to identify 1,440 repeat evaluations.

### Media types

The installed Python standard library supplies real labels from extension mappings in `mimetypes.py`. Each matching label occurs as often as it does in those mappings. The importer lowercases the type and separates its family, subtype stem and optional suffix. The measured installation yielded 220 rows with 161 distinct labels. Even saving all 59 repeated calls leaves little room for bookkeeping because a single parse is cheap.

### Orders

Each of 512 UTF-8 JSON records has an order number and two to five lines. Each line gives a quantity and a unit price in cents. The importer returns the order number, total units and total cents. All inputs and results are unique. Two equal totals would still belong to different orders. A table of earlier results cannot avoid a single evaluation by matching complete records.

## Measuring the opportunity

Run `python3 -B check.py --seed 3701 --measure` with CPython 3.10 or later. Each round builds new input objects, even where values repeat. Holding three lists alive at once lets the checks catch shared objects both within and across lists. Timing uses separate fresh items. The factory performs no lookup on a new item, so there is no advantage from a hash computed during generation.

On CPython 3.15.0 on macOS arm64, median direct CPU times over 12 rounds were 42 microseconds for media types, 1,615 for cartons, 1,043 for departments and 1,005 for orders. Building the templates for all four took 2,910.5 microseconds. Making fresh lists took another 12.5, 71, 83 and 22 microseconds respectively. The direct times cover processing and output construction. The README gives every observation.

The media corpus changes with Python releases. If the mapping source is unavailable or unsuitable, the checker reports that the generator used 192 synthetic labels. The other cases use generated data. Neither the distribution of packages nor the frequency of spelling variants is an estimate of real traffic.

Counting avoidable calls gives an upper bound on this kind of reuse. Any measured gain must pay for finding matches, building keys and restoring every output in order. Unique orders provide a control for measuring this overhead when every lookup misses.