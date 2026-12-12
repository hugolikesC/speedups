# Progress reports for a CSV importer

`stream.cases(seed)` simulates two views of an import job. Each supplies
`(names, frames, writer_factory)`. Construct the writer once with
`writer_factory(names)` and pass each complete tuple to `encode(values)`.
Every reply is an immutable ASCII JSON array of name and value pairs,
sorted by name, with compact separators and one trailing newline.

## Batch status

A large file reports after each batch. The eight integer counters give
accepted rows, batch rows, bytes read, elapsed milliseconds, processed
rows, progress in basis points, rejected rows and remaining rows. Progress
uses integer division and reaches 10,000 at completion. The times are
simulated report fields. Almost every counter changes between reports.

The writer quotes the labels once and builds a single byte template with
decimal integer fields. Each call fills it in one formatting operation.
It keeps no previous values.

## Shard queue

Four readers process 32 files. The queue reports initially and after
each round until all files finish. Each reader takes the next waiting
file on completion. A ten-segment Unicode gauge and a percentage show
the fraction processed, including rejected rows.

The label count must be a multiple of seven. After sorting by label,
each consecutive block represents one shard with the following fields.

| Field | Type |
| --- | --- |
| accepted | integer |
| gauge | string |
| rejected | integer |
| source | string |
| state | string |
| total | integer |
| worker | string or null |

The writer prepares one template per shard, including its separators.
It compares each block with its previous tuple and renders only changed
blocks. Equal tuples yield identical bytes because every field has a
fixed encoding by type. It keeps just the last tuple and byte fragment
for each shard. A single join produces the full reply. Every call still
scans all fields and copies the complete report. Broad changes leave
little work to reuse.

## Encoding and checks

The writers accept distinct string labels in any input order. An unsorted
layout incurs a permutation at each call. Both examples supply sorted
labels. Integers are plain Python integers within ±10¹⁸, excluding
booleans. Strings may have up to 2,048 code points. The writers assume
the field types above.

Labels and string values use Python's ASCII JSON string encoder. Literal
percent signs in labels are doubled in the template. Strings inserted as
values are quoted exactly once. Decimal integer formatting matches JSON,
and the absent worker is the unquoted literal `null`.

Run with Python 3.10 or later and the standard library.

```sh
python3 -B -bb check.py
```

The check compares every byte with a fresh sorted `json.dumps` reply.
It also checks worker assignments, progress, reversed layouts, field
edits and reversions, retained replies, integer bounds, unusual Unicode
and the difference between a null worker and the string `"null"`.

| Case | Seed | Frames | Output bytes | Changed units / possible |
| --- | ---: | ---: | ---: | ---: |
| Batch status | 1 | 152 | 27,882 | 1,191 / 1,208 |
| Batch status | 2 | 166 | 30,494 | 1,302 / 1,320 |
| Shard queue | 1 | 96 | 794,451 | 396 / 3,040 |
| Shard queue | 2 | 96 | 794,423 | 401 / 3,040 |

The last column compares successive snapshots. A unit is one counter
for batch status and a complete seven-field shard for the queue. No two
adjacent reports were identical. These counts describe opportunities for
reuse. The check does not measure speed.
