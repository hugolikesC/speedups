# Synthetic dashboard views of measured projects

What would a CI dashboard serialize after each of sixteen revisions? We use
two common views of the same project. A trend dashboard retains previous
measurements. A current card shows only the latest measurements. These views
are new. Every project, commit, count and timing comes from the published
[live Git study](../../../../labs/history/live/PLAN.md).

## Use the prepared snapshots

Run the checks here with Python 3.10 or newer. This requires only the
standard library and the two checked-in data files.

```sh
python3 -I -B -S check.py
```

```python
from workload import cases

views = cases()
labels, rows = views["requests_current"]
latest = dict(zip(labels, rows[-1], strict=True))
```

Call `cases()` before measuring serialization. Each dictionary entry holds
a tuple of unique string labels and a list of 16 value tuples in label
order. Every scalar is a plain string, an integer or `None`. Labels and rows
can be passed unchanged to different serializers. Setup includes reading,
checking and projecting the inputs. The workload itself runs no serializer,
Git command, network request or benchmark.

## Two projections of one record

The dictionary follows the `projects` array in
[results.json](../../../../labs/history/live/results.json). Within each
project the history comes first, followed by the current card. Both follow
the original `revisions` order, joined by project name and array position
with [counts.json](../../../../labs/history/live/counts.json). That file
stores the per-revision counts shared by the two jobs. Zero counts stay zero.

| Field in one revision | Source or meaning |
|---|---|
| `revision` | Full 40-character commit ID |
| `paths` | Number of selected Python paths |
| `checks` | Newly checked file contents |
| `payload_bytes` | Bytes of file contents read |
| `trees_read` | Directory objects read |
| `tree_bytes` | Bytes of directory object bodies |
| `trees_held` | Distinct directory objects retained after the revision |
| `structure_ns` | Median reply interval for Python outlines |
| `lines_ns` | Median reply interval for byte, line and tab counts |

The two timing fields come from `observations.tree.intervals_ns` in
each job. The [published interval definitions](../../../../labs/history/live/RESULTS.md#first-and-later-requests)
place the first reply including startup at index 0. Intervals 1 through 15
run from receipt of the previous reply to receipt of the next one. Index 16
covers final exit and is excluded. We omit the first round as warmup, then
take each position's median over the eight scored rounds, rounding down to a
whole nanosecond. These are historical response times including delivery.
They do not isolate computation or measure the cost of making a dashboard.

* `<project>_history` has one `project` field, then all nine fields above for
  each of 16 slots. For example, `r03_checks` holds the third revision's
  checks. Snapshot three fills the first three slots and leaves the other
  thirteen null. Later snapshots keep the earlier values intact. This models
  a trend panel whose columns are fixed for a known reporting window.
* `<project>_current` has `project` followed by the nine fields without slot
  prefixes. Each update replaces that card's contents with the latest record.

## How much actually changes?

For adjacent snapshots we count unequal values at the same field position.
The first snapshot supplies the starting state and is excluded from this
change count. All 16 snapshots remain in each returned list.

| Project | History changes per update | Current changes per update | Current total over 15 updates |
|---|---:|---:|---:|
| requests | 9 / 145 | 3–7 / 10 | 77 / 150 |
| flask | 9 / 145 | 3–7 / 10 | 90 / 150 |
| pytest | 9 / 145 | 5–8 / 10 | 101 / 150 |
| speedups | 9 / 145 | 6–9 / 10 | 120 / 150 |

The current view is denser and much smaller. Comparing the two views changes
width, null frequency and the number of fields changed together. Compare
serializers on the same view. These are four measured histories viewed
twice. They provide no evidence about arbitrary applications, expanding
schemas, nested output or end-to-end Git performance. The preparation uses
each recorded revision once per view with no replay, added samples or
simulated measurement values.

## Integrity

`workload.py` pins both input files by SHA-256 after normalizing CRLF to LF.
It checks that the results identify the pinned counts file. The checks also
verify the results digest, revision IDs, interval totals, snapshot digests,
schema, type bounds and order. A second reconstruction uses named fields and
exact rational medians to compare every returned cell. The SHA-256 of the
ordered cases encoded with `json.dumps(views, separators=(",", ":"),
ensure_ascii=True).encode("ascii")` is
`7f8ee5d16164f2a12a7c0cb6b5788be479840478404d79662fc619fa07ef21fa`.
