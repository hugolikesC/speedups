# Placing photographs in a printed catalog

A page proof needs the position and scaled dimensions of each photograph
before clipping it to its frame. Each row describes one placement. Page
coordinates start at the upper left, increase rightward and downward, and
use tenths of a millimeter. Image dimensions are in pixels.

## Input and output

The row has 13 nonnegative integer fields below 2³⁰, in this order.

| Index | Meaning |
|---|---|
| 0 | Frame ID, stable across revisions |
| 1, 2 | Left and top of the outer frame |
| 3, 4 | Frame width and height |
| 5 | Equal inset on all four sides |
| 6 | Height reserved for a caption below the picture |
| 7, 8 | Positive source width and height in pixels |
| 9 | A quarter turn when 1, no rotation when 0 |
| 10 | Fit when 0, fill when 1 |
| 11, 12 | Horizontal and vertical pan fractions in thousandths, from 0 to 1000 |

After insets and caption space, both opening dimensions must be positive.
The result is a tuple of frame ID, left, top, drawn width and drawn height.
A cropped picture can extend beyond the page. The renderer applies the clip.

Rotation swaps source dimensions. Fit uses the smaller scale factor,
rounds dimensions down to at least one unit and centers the picture.
Fill uses the larger factor and rounds up. The pan fraction determines
how much overflow to put left of or above the opening. Both centering and
pan offsets round down. For example, filling a 400 by 200 opening with a
3 by 2 image gives 400 by 267. Vertical pan 500 puts 33 units above the
opening and 34 below.

## Workloads

`cases(seed)` returns two streams of 720 snapshots, each with an empty
request tuple. Both start with a proof of 240 photographs on 40 A4 pages.
The seed varies source sizes, frame settings and editing choices.

- Ordinary editing keeps one page active. Each of 80 edits changes a
  selected frame's rotation, fit mode, caption, inset or crop controls.
  The editor redraws all six pictures on that page after each edit.
  The other 234 frames remain idle.
- The adverse design review reproofs the entire catalog twice. One version
  adds 1.5 mm of inset. The other uses three columns and two rows per page
  with the original insets. Every frame needs updated geometry.

`compute` uses integer cross products to choose the limiting axis.
`special` keeps the last row and placement per frame ID in a fresh
dictionary, reusing the placement only when the full row matches.
It returns every reply in stream order. With fixed row width it needs
expected linear work and one cache entry per distinct frame, plus output.
Comparisons and cache updates can add work when every frame changes.

The model takes measured caption heights as input. It does not measure
type, resample pixels or perform pagination. Run `python3 -B check.py`
in this directory with Python 3.10 or newer to compare both methods with
independent rational scaling on both seeds and boundary cases.
