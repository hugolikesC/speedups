# SQL diagnostic panels

A terminal steps through one error at a time. An editor keeps a full set of
findings on screen while the user edits, fixes and undoes changes. These
synthetic views illustrate two different costs of publishing complete JSON
snapshots. The terminal can insert its text directly. The editor must preserve
quotes, Unicode and line breaks in source excerpts.

Run `python3 -B -bb check.py` with Python 3.10+ and the standard library.

```python
from stream import cases

names, frames, factory = cases(1)["editor-findings"]
writer = factory(names)
replies = [writer.encode(values) for values in frames]
```

Both writers require distinct string labels in ascending Python string order.
They escape the labels when constructed. Each reply is a compact JSON array of
label and value pairs, encoded as ASCII bytes with a final newline. Strings
may contain at most 2,048 code points. The writers assume their input schemas
have already been enforced.

## Terminal review

`terminal-review` follows 128 ambiguous column references in generated views.
All 11 values are display strings, including a one-based line and an inclusive
column range. Each step replaces the SQL excerpt, explanation and view name.
The rule, language, project, severity and tool stay the same.

**Value alphabet** — Printable ASCII from U+0020 through U+007E, excluding
double quote and backslash. Single quotes around SQL literals are safe here.
This constraint comes from the query generator. Arbitrary terminal input and
pasted source fall outside the schema.

The writer stores alternating pieces of JSON punctuation and slots for values.
It replaces every value with one extended slice assignment, joins the text and
encodes it. This path needs no comparison with the previous report. The cost
of copying long messages remains even when metadata stays fixed.

## Editor findings

`editor-findings` covers four documents with 30 updates each. Four text fields
describe the document. Each of 16 fixed positions then holds six fields in
order — code, column, line, message, severity and source. Column and line are
plain integers from −10¹⁸ to 10¹⁸. All other populated fields are plain strings.
Positions in the examples are one-based and a tab counts as one character.
A cleared finding has six `None` values together.

The writer splits each tuple into the header and the 16 findings. It uses
Python's ASCII JSON string encoder for text and decimal formatting for the two
integers. Each position retains the current and last displaced group with its
encoded bytes. A new finding requires encoding all six fields even if only a
column changed. The writer also keeps the two most recent distinct input
tuples with their replies. An undo or repeat can skip assembly. On a miss it
compares against the last assembled groups, restores or replaces changed
fragments and joins the full reply into fresh bytes.

## Reproduction checks

| View | Seed | Total bytes | Changed slots | Consecutive repeats |
| --- | ---: | ---: | ---: | ---: |
| Terminal | 1 | 105,651 | 634 | 0 |
| Terminal | 2 | 105,620 | 627 | 0 |
| Editor | 1 | 1,049,549 | 990 | 9 |
| Editor | 2 | 1,040,804 | 1,004 | 12 |

Changed slots compare adjacent tuples. There are 1,397 comparisons per
terminal history and 11,900 per editor history. Another 12 and 18 editor
updates, respectively, return to the preceding distinct frame. These are
workload counts. No study timings were taken.

The check compares every reply byte for byte with sorted `json.dumps` output.
It interleaves writers using different labels, repeats the run with fresh
state and rechecks saved replies. Extra cases cover the entire terminal
alphabet, control characters, percent signs in labels, combining marks,
non-BMP text, maximum lengths, integer limits and repeated slot replacement.
