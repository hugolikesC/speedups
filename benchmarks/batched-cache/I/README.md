# Query highlighting and print previews

Each request ID is the exact text to process. Both evaluators use only their input and fixed parsing rules. They keep no results across calls.

Run the checks from this folder with Python 3.10 or newer and the standard library.

```sh
python3 -B check.py
```

```python
from cases import cases, highlight, page_count

assert highlight("SELECT 2") == b"KKKKKK.N"
assert page_count("1,3-6,4-9,9") == 8
for name, evaluate, batches in cases(131047):
    answers = [[evaluate(text) for text in batch] for batch in batches]
    print(name, len(answers))
```

## Query editor

`i-highlights` renders five views of a notebook containing nine generated sales queries. Each view lasts six frames. A batch holds the 12 to 27 visible lines in one frame. The view scrolls and can revisit lines. On the fourth frame an edit replaces the first visible sales threshold, if one is present. Each snapshot has its own list. Unchanged lines share the original strings and earlier snapshots retain their text.

The evaluator returns one style byte per Unicode character. It marks keywords with `K`, identifiers with `I`, numbers with `N`, string literals with `S`, line comments with `C` and the remaining characters with `.`. Blank lines return empty bytes. The small dialect allows doubled quotes inside quoted tokens and treats `--` inside a string as text. All tokens end on the same line. A full SQL editor would also need context for multiline tokens.

A blank line or a comment requires little scanning. A conditional aggregate contains many tokens. Overlapping views and recurring query fragments repeat both kinds of work.

## Print queue

`i-pages` counts the distinct pages requested for each print job in 45 previews of 24 to 44 jobs. It assumes valid one-based page numbers and inclusive ascending ranges within the document. A single number or range can be counted directly. For a comma list the evaluator sorts the intervals and counts only the uncovered part of each. Order, copies and document-specific limits are outside the calculation.

Each draw has a two-thirds chance of using a short form such as `1` or `2-4`. These strings come from a fixed tuple. The remaining jobs combine generated page numbers into a selection of a cover and several sections of a longer report. Sections can overlap or arrive out of order. This is the difficult stream for reuse. The six short forms recur, while every multi-part selection is distinct on each of the two seeds.

## Reproducibility

| Stream | Seed | Batches | Requests | Distinct IDs |
|---|---:|---:|---:|---:|
| i-highlights | 131047 | 30 | 558 | 40 |
| i-highlights | 700823 | 30 | 558 | 45 |
| i-pages | 131047 | 45 | 1525 | 541 |
| i-pages | 700823 | 45 | 1523 | 543 |

`check.py` compares every answer with a separate character scanner or a set of expanded page numbers. It verifies replay, plain types and sizes, then checks a digest covering the name, batch boundaries, request strings and answers. The data are synthetic. The proportions describe these generators and do not estimate usage across applications.
