# Choosing timeline labels at every viewport width

An editor previews a fixed timeline through windows of different widths.
Each event has a short label and a more informative caption, both aligned
to the event's right edge. Text may touch another label at a boundary but
cannot overlap it. The editor needs the greatest total display priority
at each possible right cutoff, including zero. Recovering the chosen
labels would require a separate reconstruction step.

## Encoding for target A

The `schedule` operation can solve this weighted interval scheduling problem.
A row `(end, start, priority)` offers the best score through `start` plus the
label's priority. A zero-weight edge from the preceding column also lets
the editor leave space unused. These choices cover every layout because
any label ending at the cutoff must follow a layout that ends by its start.
Two variants at the same event share space, so at most one can contribute.

The grid has 120 columns of eight pixels. Label widths include padding
and round up to whole columns. Anchors stay fixed as the viewport changes.
The generator supplies synthetic measurements and priorities. Font measurement
and drawing are outside this calculation.

## Two editing patterns

The original dependency example changes delays on a fixed graph. The two
new streams begin with the same drawing. Most columns have one edge that
copies a score. At each event, two more edges compete with it. A caption
edit can change the source of an edge while preserving its destination.

* **Ordinary editing** changes a single caption's width or updates the
  priorities of both variants of one event. Rounding can leave a width
  unchanged. The editor makes twelve revisions.
* **Type previews** change the size of all text at once. Eight previews
  range from 80% to 135% and return to the original scale. Each batch
  replaces only spans whose rounded width changed. Many labels can change
  their starting columns together.

## Specialist and limits

`special` groups rows by destination on each call. It records where the
only choice is to copy the previous score and fills those runs in bulk.
It applies one batch at a time, in order, then checks groups from the
earliest edit. If scores stay equal through the last edit, the old reply
still holds. At the first changed score it rebuilds the remaining suffix
and saves a new immutable tuple.

The specialist also accepts general valid `schedule` inputs. A destination
without an incoming edge resets to zero. Editing a skipped copy edge
inserts its group into the sorted list, which can shift the rest of the
list. Grouping costs a full initial pass. A change near the left edge can
require a full redraw of the scores, and densely labelled charts leave
few runs to fill.

Run `python3 -B check.py PATH_TO_TRIAL.py` with Python 3.10 or later.
The checks compare all four methods against a forward graph traversal.
The chart cases also use an independent weighted interval calculation.
