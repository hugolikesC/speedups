# Scene extents and responsive panel layout

Run `python3 -B check.py` with Python 3.10 or later. Both synthetic cases
use the standard library.

```python
from workload import cases

initial, count, compute, frames = cases(1)["canvas-extent"]
```

Each frame pairs a dictionary of input replacements with an ordered tuple
of question IDs. Apply all replacements, including those in frames with no
requests. To answer question `q`, call `compute(q, read, ask)` with access to
the current input slots through `read(i)` and lower-numbered questions through
`ask(p)`. Multiple clients can request the same answer in a frame.

## Canvas extent

An editor reviews twelve movable groups. Each has two tabs of four widgets.
Only visible widgets on the selected tab contribute to the group's bounding
rectangle. The editor translates each widget into canvas coordinates, adds
padding once around the group and takes the bounding rectangle of the
groups. Empty extents return `None`. Coordinates can be negative or zero.
Overlaps are allowed. There are no rotations or occlusion effects.

Selection handles, a minimap and an inspector share edge queries. Most
edits affect a single group. During a tab switch a background update
changes an inactive widget. Another edit arrives while the entire group
is hidden and no paint is requested. Showing the group again must expose
both changes.

Questions 0–11 return selected tabs, 12–395 give widget edges and 396–447
give group edges followed by canvas edges. Each rectangle uses left, top,
exclusive right and exclusive bottom order. Questions 448–473 give widths
and heights for the groups and finally the canvas.

## Inspector reflow

A preview sweeps through widths and scroll positions, changes panel modes
and probes pointer hits. Eight panels each contain ten rows. A hidden panel
takes no space. A collapsed one retains its 24-pixel header. Open panels
wrap labels in fixed eight-pixel cells after reserving 40 pixels for controls.
Each row takes eight pixels of padding plus 16 per line. Changing one width
can move rows throughout the document.

Question 0 gives text capacity. Questions 1–88 give row then panel heights,
89–90 document height and clamped scroll, 91–178 panel then row tops, and
179–266 visible row then header heights. Absent tops return `None`.
Question 267 returns the row (0–79) or header (80–87) under the pointer,
or `None` outside the content. Hit regions span the full width and exclude
the right and bottom edges. This models fixed-cell wrapping without font
shaping or word breaks.

## Verification

The checker independently constructs rectangle unions and a vertical
strip of pixel labels. It verifies every answer, detects reads of hidden
widget data and checks call depth including memoized children.

| Case | Inputs | Questions | Frames | Requests | Peak depth |
| --- | ---: | ---: | ---: | ---: | ---: |
| Canvas | 540 | 474 | 120 | 4,632 | 6 |
| Inspector | 173 | 268 | 100 | 9,600 | 8 |

| Case and seed | Distinct frame and question pairs | Changed answers among questions reached in adjacent frames |
| --- | ---: | ---: |
| Canvas 1 | 28,080 | 587 / 24,294 |
| Canvas 2 | 28,080 | 572 / 24,294 |
| Inspector 1 | 23,927 | 7,652 / 20,923 |
| Inspector 2 | 23,923 | 7,961 / 20,918 |

Counts include nested questions reached from real requests, with a fresh
memo per frame. They exclude extra verification probes. An equal answer can
still depend on a different widget after a tab switch. These counts measure
answer changes and give no timing or speedup estimate.
