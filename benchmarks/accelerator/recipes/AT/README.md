# Choose a public garden's next print run

Garden staff revise a sheet for each section while planning an exhibit.
Each proposed sign has its own gap on a rail. The print desk can handle
k signs in one run. After each revision it previews the k locations
with the largest estimated daily audiences. Only the final plan goes
to print.

A payload pairs k with an ordered tuple of frames. Each frame contains
the complete section sheets in walking order. The search accepts whole
lines like this one.

```text
PRINT 200mm near=100 far=90 | YELLOW SNAPDRAGONS
```

Sheets use LF line breaks. Headers and HOLD lines are ignored. The four
captures give the usable width in millimetres, two nonnegative daily
visitor counts and a title in uppercase ASCII words separated by single
spaces. Each frame needs at least k eligible requests.

## Fitting and selection

A sign can use one or two rows of fixed-width type. The large template
uses 20 mm per cell and reaches both paths. The compact template uses
12 mm per cell and counts only visitors on the near path. These are
planning assumptions. Every title must fit the compact template. The
example above reaches 100 visitors because SNAPDRAGONS needs 11 cells.
Giving it 220 mm makes large type possible and raises the estimate to 190.

For c available cells per row and a title of length n, a space at
zero-based position i can separate two rows if n - 1 - c ≤ i ≤ c.
A bounded string search tests this condition. The print ticket uses
one row when possible and otherwise the latest fitting break.

The ordinary solution scans with `finditer` and uses a stable descending
sort. The integrated solution searches all sheets together and passes
the capture tuples in reading order to `map` for template selection.
The `then` stage calculates the audience and `top(k)` returns positions.
Both paths break ties by sheet order and then text order, keeping
duplicate requests distinct. Each ticket gives the zero-based section,
half-open character span of the request line excluding its newline,
cell width, printable rows and audience.

## What can be reused

The local stream edits one line in one of five sheets per revision.
Search can reuse unchanged sheets. Even when an edit shifts later text,
identical captures can reuse a fitting decision. Distinct titles with
the same template and counts share an audience calculation. Positions
always refer back to the current hits for fresh offsets.

The turnover stream replaces all five drafts. Hashing documents,
materializing hits, tracking keys and repeating the fit for the winners
can outweigh savings when these simple calculations rarely recur.
