# Library availability and multilingual previews

A library publishes a branch availability board and a catalogue preview
for one edition at a time. Each refresh sends the writer a complete tuple
of values. The labels stay fixed. Both views use fictional books and
synthetic circulation data. The two test seeds produced these frame counts
and cumulative reply sizes.

| View | Labels | Frames per seed | Bytes for seed 1 | Bytes for seed 2 |
| --- | ---: | ---: | ---: | ---: |
| `j-loan-counts` | 240 | 120 | 403,440 | 403,440 |
| `j-edition-previews` | 10 | 144 | 62,892 | 63,461 |

## Run

Use Python 3.10 or later with the standard library.

```sh
python3 -B -bb check.py
```

```python
from stream import cases

names, frames, make_writer = cases(1)["j-loan-counts"]
writer = make_writer(names)
opening = writer.encode(frames[0])
latest = writer.encode(frames[1])
```

Each writer sorts unique string labels before escaping them and handles
permuted input. It returns immutable ASCII bytes containing a compact JSON
array of label and value pairs followed by a newline.

## Loan counts

Twelve branches carry four to nine copies of each of twenty featured
titles. A label such as `B03/T17`
identifies a branch and title. Each value is a plain integer from **0 to 9**
counting copies ready to borrow. Fifteen days of loans, returns, reservations
and closing checks produced 6,069 changed counts across 57,120 adjacent
slot comparisons for the two seeds.

Every quoted label in this view occupies nine bytes. The first count is at
zero-based offset 12, with subsequent counts 14 bytes apart. The writer
translates the entire tuple to ASCII digits, fills those positions with one
strided slice assignment and copies the buffer to immutable bytes. An equal
tuple can reuse the previous reply. Unequal escaped label widths use a
decimal format string instead. Use one writer per stream because the buffer
is mutable. Counts with more than one digit require a different layout.

## Edition previews

A visitor browses five recommendations and steps back through one to three
cards. Twenty visits cover twenty works in English, Spanish, French, Japanese
and Arabic. Edition availability is generated separately from the branch
board. Eight of 88 revisits across both seeds include a new hold. At least eight of ten
fields changed on 277 of 286 adjacent transitions.

In ascending label order the ten positions are `accession`, `available`,
`branch`, `collection`, `excerpt`, `language`, `pages`, `shelf`, `title` and `year`.

- `accession`, `branch`, `language` and `shelf` use only ASCII letters, digits,
  hyphens and slashes. The writer can insert these codes directly in quotes.
- `available`, `pages` and `year` are plain decimal integers.
- `collection`, `excerpt` and `title` accept arbitrary Unicode. The standard
  JSON string encoder escapes them before insertion.

The writer builds one format string and caches up to eight replies keyed by
the complete card. This permits reuse on back navigation while a changed
count for the same accession still yields a fresh reply.

Inputs must satisfy the schemas above. Integers fit the inclusive range
−10¹⁸ to 10¹⁸, with the tighter limit on loan counts. Booleans are excluded.
Strings contain at most 2,048 code points. The checks compare full bytes
with the standard JSON reference in both directions and exercise escaped
labels, reordered inputs, integer limits, changed counts and retained replies.
The figures describe the data and output sizes. No runtime was measured.
