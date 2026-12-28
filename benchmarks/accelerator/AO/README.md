# Home meter import and export heatmap

A household viewer colors each hour of a meter report by the direction and size of the net electricity flow. Positive watt-hours mean imports and negative watt-hours mean rooftop surplus exported to the grid. A slider previews the effect of adding or removing a steady load. This is a synthetic display model.

## Report settings

Each frame replaces the listed settings before evaluating its readings, in order and including duplicates.

| Field | Meaning |
| --- | --- |
| `shift_wh` | Signed change in watt-hours applied to every hour |
| `import_wh` | Positive hourly reference for the strongest import shade |
| `export_wh` | Positive export reference, or zero to use the import reference |

The score adds the shift to a reading and expresses the result in thousandths of the applicable reference, rounding toward zero. Zero needs no reference. Exports use the import field only when the two scales are linked. The display awards one step in the direction of flow for each threshold reached at 5%, 25%, 50%, 75% and 100%. The result ranges from −5 to 5. With both scales at 1,000 Wh and no shift, −250 Wh gives −2, −249 Wh gives −1, 49 Wh gives 0 and 50 Wh gives 1.

The ordinary stream has 32 views of a seven-day report. It adjusts the load, unlinks and tunes the two scales, receives corrections to two readings, then links the scales again. The adverse stream pages through 26 different weeks of an archive, with partial weeks at the ends and occasional setting changes. The meter model includes daily demand peaks, an appliance cycle, variable sunlight and readings rounded to five watt-hours.

## Move the color boundaries

For a threshold t in thousandths and positive reference R, the minimum absolute energy needed to reach it is `ceil(t × R / 1000)`. Call this integer d. At shift h the import step begins at raw reading `d − h`. The export step still applies at `−d − h`, so the first reading that leaves that negative shade is `1 − d − h`. The extra one preserves equality on the export side.

Putting the export boundaries in reverse threshold order and the imports in forward order gives ten nondecreasing boundaries. The color equals the number of boundaries at or below the raw reading, minus five. Coincident boundaries count separately. This replaces the two stages with one binary search per reading on a fresh page.

On the first settings change that moves boundaries on a repeated page, the specialist sorts the readings and keeps their original positions. For each boundary, a lower-bound search gives the number of readings strictly below it. When that count rises from a to b, exactly the sorted positions in the half-open interval from a to b lose one step. A falling count adds one step on the reverse interval. Each boundary contributes independently. Applying the differences at the saved positions preserves ordering and duplicate readings. If there are more crossings than items, the specialist repaints the disjoint new color ranges once. Unchanged cuts allow reuse of the immutable reply.

## Transfer and limits

A runtime can apply this shortcut to an ordered score followed by a fixed category scale when it can establish monotonicity and compute the exact first input for each step. It can track those boundaries for a whole group of readings. An edit may change every intermediate score while leaving almost all visible categories alone. Sampling a few inputs cannot establish the required ordering.

| Ordinary views with only a shift edit | Reading positions | Changed scores | Changed colors |
| --- | ---: | ---: | ---: |
| Seed 1 | 2,352 | 2,352 | 68 |
| Seed 2 | 2,352 | 2,352 | 125 |

These counts compare consecutive equal pages. They exclude setup and output construction. For n readings the reusable index costs O(n log n) to build and O(n) storage. A later edit needs ten lower-bound searches and at most n color updates. Comparing complete pages and freezing a changed reply can each take O(n). The archive has no consecutive equal pages, so it uses only the fresh-page calculation.

Run `python3 -B check.py` to check both streams, retained replies, conditional field reads, a hand-calculated strip and a grid of small references and large shifts. A separate percentage comparison by cross multiplication checks the display rules against the full two-stage evaluation.
