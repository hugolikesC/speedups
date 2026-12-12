# Traffic corridor comparison

An operator pages through two roads at a time, comparing speeds upstream and
downstream of six junctions on each road. A condensed view shows incident
priorities and messages. The usual view shows sensor comparisons, and a full
view includes every column. A detail pane repeats fields for a focused site.
The roads, readings and bulletins are synthetic.

Run `python3 -B -bb check.py` with the Python 3.10+ standard library.

```python
from workload import cases, special

initial, count, compute, frames = cases(1)["corridor-comparison"]
reports = special(initial, count, compute)
results = [reports.apply(edits, page) for edits, page in frames]
```

Each sweep pairs 16 roads in a new shuffled order. Two road feeds refresh
between pages on a separate schedule. Draft incident notes can change before
publication. A live notice can be revised or cleared while its road is off
screen. Five updates apply edits without requesting a page.

## Slots and rules

Road `r` starts at input `50*r`. Its first two slots set the minimum sample
count and queue threshold in km/h. Each of six junctions then has eight slots
in order — upstream speed and count, downstream speed and count, normal speed,
incident category, note and location. Speeds are integers from 0 to 200 km/h
or `None`. Normal speed and the gap threshold are integers from 1 to 200.
Counts are nonnegative integers and the sample minimum is a positive integer,
both at most 10¹⁸. Categories are `None` or text up to 64 characters. Notes
and locations allow 1,000 and 96 characters respectively. Missing speeds and
small samples independently invalidate readings. A measured zero remains valid.

Question offsets are relative to `40*r`. Within each six-question range,
the junction index runs from zero through five.

| Offset | Result |
| --- | --- |
| 0–5, 6–11 | Trusted upstream and downstream speeds |
| 12–17 | Upstream minus downstream, or `None` if either is missing |
| 18–23 | Downstream as a percentage of normal, rounded down, or `None` |
| 24–29 | Priority |
| 30–35 | Bulletin text or `None` for clear traffic |
| 36, 37 | Valid downstream count and count with priority at least 3 |
| 38, 39 | First highest-priority site and its bulletin, both `None` if clear |

A confirmed `Closed` report ranks 5. Other active reports rank 4. They
override inference while the underlying measurements remain visible. A queue
ranks 3 when downstream speed is below 50% of normal and the gap reaches the
road threshold. Other speeds below 75% rank 2. Missing downstream data ranks
1 and clear traffic ranks 0. These rules compare independent reports and
readings without simulating traffic flow.

## Direct control

All dependencies stay inside one road. The specialist marks every edited road
stale and waits until it is requested. One pass then fills its 40 answers and
summaries. A single `itemgetter` selects road IDs and then gathers the answers
in caller order, including duplicates. Empty and singleton pages have separate
paths. State consists of the current inputs, a fixed index, the answer table
and at most 16 stale road IDs. A one-field request can incur a full road
refresh, and an edit that leaves the answer unchanged still invalidates it.

The check compares the specialist with a fresh recursive memo on each frame.
It also probes all question IDs, tied reports, exact thresholds, silent edits
and retained results. The table excludes those extra checks. Disjoint pages
have no road in common with the previous nonempty page.

| Seed | Requests | Distinct frame and question pairs | Disjoint transitions |
| --- | ---: | ---: | ---: |
| 1 | 7,020 | 9,224 | 114 of 122 |
| 2 | 7,404 | 9,299 | 121 of 122 |

Both histories have 128 frames and a maximum call depth of five. These are
workload counts. No timings were taken.
