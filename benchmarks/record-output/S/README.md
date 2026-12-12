# Pickup policies and catalog validation

These two synthetic streams model applications that publish complete JSON snapshots. Run `python3 -B check.py` in this directory with Python 3.10 or newer. The check uses only the standard library and measures no elapsed times.

Call `workload.cases(seed)` to get both lists of `(table, values)` pairs. Each table maps names to integer versions. Each values dictionary contains exactly the versions live in that frame. A stream assigns IDs by the full tuple of fields needed to render a payload, retaining the mapping through absences. Even an unchanged poll builds fresh dictionaries and lists. Treat the snapshots as read-only. IDs are local to each stream.

## Pickup policy defaults

A chain publishes effective pickup rules daily for 24 days, starting on a Monday. Each of eight regions has 14 counters and two lockers. One region closes counters early on weekends. A single store hosts training sessions, another region adds preparation time for two days, and a six-day promotion extends the default closing time. All 16 lockers retain their own closing time. The promotion changes 112 bindings when it starts and 112 when it ends. The seed changes the assignment of policies to locations while the event calendar stays fixed.

## Catalog validation upgrade

Ten suppliers append 12 to 32 rows per active feed across 18 upload waves. All participate initially and eight participate in each subsequent wave. Each feed publishes cumulative column reports with integer bounds, blank and range counts, and the first rejected line and value. A revised profile tightens eight upper bounds, requires dispatch time and activates an optional ninth column. Wave six previews the revision and restores the old profile on identical input. Wave twelve adopts it. These extra publications bring the total to 21 snapshots. The seed affects the active feeds, row counts and individual cells.

## Checks

The checker compares the full JSON bytes for every use of an ID, including after rollback. It serializes retained snapshots again after regenerating the data and tests optional blanks, inclusive limits and source line numbers on a five-row example.

| Seed | Stream | Frames | Bindings | Changes | Unchanged polls | Distinct IDs | Returning IDs | Output bytes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1, 2 | Pickup | 24 | 3,072 | 344 | 11 | 16 | 6 | 520,208 |
| 1 | Catalog | 21 | 1,760 | 1,406 | 0 | 1,374 | 81 | 341,213 |
| 2 | Catalog | 21 | 1,760 | 1,406 | 0 | 1,371 | 81 | 340,162 |

Changes count additions, removals and replacements across consecutive tables. Returning IDs count distinct versions restored after at least one complete frame of absence. Output size includes every frame, sorted by name and expanded to compact ASCII JSON with one trailing LF per frame. Construction and validation of input records happen before serialization. The streams omit transport, storage and concurrent updates.
