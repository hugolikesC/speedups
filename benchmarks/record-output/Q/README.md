# Document autosaves and handbook moves

Run `python3 -B check.py` in this directory with Python 3.10 or later.
Only the standard library is needed. `workload.cases(seed)` returns a dictionary
of two synthetic document histories. Each entry in a history is a full
`(table, values)` snapshot. Paths map to integer version IDs in `table`,
and `values` holds exactly the live payloads. Version IDs start at zero in
each history and keep the same serialized payload whenever they return.

| History | Snapshots | Paths per snapshot | Total rows | Seed 1 bytes | Seed 2 bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| `manuscript-edits` | 20 | 66–67 | 1,326 | 241,589 | 241,572 |
| `handbook-moves` | 19 | 80–112 | 1,824 | 180,700 | 180,570 |

Byte totals include the initial state, unchanged snapshots and one final
line feed per snapshot. The reference serialization sorts paths as Python
strings before escaping, preserves payload dictionary order and emits
compact ASCII JSON.

## Editing a field guide

Six survey sites each start with a heading and ten sightings. A block's
path records the site and its position, so inserting a block can change the
meaning of several paths within that chapter. The rich text includes
emphasis, accents, quoted names and a nested quotation.

The editor types a plate reference across four autosaves and pauses. In
another chapter the editor splits a paragraph, undoes and redoes the split,
revises the second half and joins the two parts. The original plate reference
turns out to belong elsewhere. Its old paragraph version returns at snapshot
11 after ten snapshots away, counting the initial state as zero. The editor
then cites the correct sighting and inserts, removes and restores a quotation.

## Moving a workshop handbook

A publication manifest lists titles, revision numbers and reading times.
Each of six studios has twelve local pages and links to the same four
shared pages. The initial 96 paths therefore use 76 versions. The publisher
changes the root directory, then expands six studio codes to full names
in separate steps. All 192 path changes preserve the underlying versions.

A review directory starts as a copy of one studio. Three edits are published,
rolled back and published again. A shared page revision changes six paths
at once. Withdrawing a different studio drops 16 paths and 12 live versions.
Restoring it brings all twelve back. Some polls return the same mapping in
reverse insertion order.

## What the checks cover

A private seeded generator varies the field notes, edit locations, directory
order and page revisions. Each snapshot owns its mutable data. The checks
repeat both seeds, compare ordered inputs and full output bytes, verify
payload stability across gaps, and check that no mutable container is
shared between snapshots. They also check the editing and publication
sequences, including preservation of text across splits and joins.

These are scripted transitions over invented content. They exclude document
construction, filesystem access and concurrent edits. The byte counts measure
output volume only. Neither stream establishes a timing advantage.
