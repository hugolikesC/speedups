# Dispatch days for clothing variants

A clothing shop displays a dispatch badge for each size selection in a catalogue preview. The grid has two selections for every style and colour. A featured strip repeats some of those variants. The WATCH result for each refresh contains one integer per position in display order, including all repeats.

## Rules

The shop has 12 styles, 8 colours and 8 sizes, numbered from zero. A family is a style and colour pair. Its number is `8 * style + colour`. The item number is `8 * family + size`. The following 124 fields are present throughout a job. Durations and waits use working minutes.

| Field | Meaning |
| --- | --- |
| `stock_0` through `stock_95` | Each integer from 0 to 255 has one bit per size. Bit zero is the smallest size. A set bit means ready stock. |
| `fabric_0` through `fabric_7` | Wait for cloth of each colour, from 0 to 10080, or −1 if unavailable. |
| `line_0` through `line_5` | Wait for the sewing line shared by styles 2j and 2j + 1 on line j, from 0 to 10080, or −1 if paused. |
| `work_0` through `work_11` | Sewing time for each style, from 1 to 480. |
| `orders` | 1 accepts made-to-order sales and 0 suspends them. |
| `packing` | Final packing delay for any dispatch, from 1 to 1440. |

All replacements take effect before scoring. Ready stock only needs packing. Other sizes require open orders, available cloth and an active line. The waits for cloth and the line overlap, so sewing starts after the longer wait. Add sewing and packing to get the score. An unavailable size scores −1 and displays 0. Positive scores round up to 480-minute working days, with 7 covering day seven and beyond.

For example, a roll arriving in 390 minutes and a line opening in 120 minutes allow 60 minutes of sewing and 30 minutes of packing to finish on day one. A one-minute delay to that roll moves the badge to day two. A stocked size still displays day one.

## Specialist

Each call builds a table of field locations and 96-bit masks identifying the families each field can affect. A stock edit touches one family, a style touches eight, a colour touches every eighth family, a line touches sixteen, and either shop control touches all families. The first frame visits all families. Later frames take the union of masks for actual value changes, so simultaneous changes require only one visit per affected family.

Within a family, size affects only the stock test. Each visit can fill eight slots using the shared ready badge and at most one made-to-order calculation. Equal badges or full stock reduce to a uniform block. Comparing the effective mask and badges with the previous block description avoids writing identical blocks. The underlying fields retain every change, including edits while orders are suspended. Thus a later split into distinct badges uses current stock. An unvisited family has unchanged inputs on every possible branch. Gathering from the resulting 768 slots with `itemgetter` preserves duplicates and order and produces independent immutable rows.

## Coverage and limits

Ordinary refreshes change a few size selections and reflect sales, returns and occasional production updates. During the adverse promotion, warehouse batches replace many stock masks, selections rotate and packing estimates fluctuate across a working-day boundary. Orders sometimes close and reopen.

The checker counts potential family visits independently from each family's field names. Visiting all 96 families on all 28 frames would take 2688 visits. Grid changes compare 192 positions across 27 transitions, excluding the featured strip. Requests include the strip.

| Seed | Stream | Requests | Changed grid positions out of 5184 | Family visits out of 2688 |
| --- | --- | ---: | ---: | ---: |
| 1 | Ordinary | 5628 | 89 | 481 |
| 2 | Ordinary | 5607 | 105 | 490 |
| 1 | Adverse | 5608 | 1187 | 2651 |
| 2 | Adverse | 5596 | 1246 | 2665 |

These counts describe work selection. Setup, processing replacements, comparing block descriptions and gathering every requested position still cost work. Static masks include some inactive branches. Frequent packing edits can erase almost all reuse between frames. Eager expansion also wastes space and work when requests cover only a small part of a large catalogue.

A general runtime could accept a declared grouping and a selector for a small number of shared calculations per group. It could merge overlapping invalidations before evaluating groups, compare projected outputs before propagating changes, then gather by position. This requires evidence that the selector captures every way a member influences the result. Equal observed badges alone cannot establish that property. For sparse requests the runtime could materialize only requested groups, keeping unvisited groups marked stale until needed.

Run `python3 -B check.py` for both streams on seeds 1 and 2, a hand-calculated sequence and boundary checks covering every stock mask. The checker compares full replies with fresh scoring and verifies raw scores and badges with a separate calculation.
