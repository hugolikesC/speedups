# Range summaries with a reversible split log

**The choice of when to share matters.** On 24 hourly reports over a
corrected visitor log, the submitted strategy declines batches above 16
reads. It sends 49,168 signed changes to its scanners. The alternative
sends 2,072 and restores 46 split boundaries. On eight short, overlapping
windows the result reverses. The trial sends 117 samples and the alternative
sends 768. Neither count establishes elapsed speed.

Run `python3 -B check.py /path/to/trial.py` with the accompanying range
trial. Both seeds give these sums of lengths passed into local reducers.

| Input | Requested | Trial | Competitor |
| --- | ---: | ---: | ---: |
| Hourly corrections | 49,168 | 49,168 | 2,072 |
| Two distant tracks | 8,192 | 2,156 | 2,156 |
| Short windows | 768 | 117 | 768 |

On all four supplied workloads the two methods agree in scanner volume.
Assembly can cost more here. For the first visitor log the trial makes 267
joins. The competitor folds 296 summary references across eight replies and
restores 78 splits, equivalent to 366 binary joins excluding identities.
Scanner lengths also omit internal passes such as finding both extrema.

## How the competitor works

For queued splices, keep a sorted list of live boundaries. Save the fragment
IDs in each read. Splitting a fragment keeps its ID on the left and allocates
a new ID on the right. If previously requested, both children inherit that
demand and the split goes in an undo log. Deletions remove live IDs without
destroying earlier references. Scan demanded leaves once. Answer reads
backwards, undoing each read's splits in reverse order by joining the right
summary into the left ID. This restores every ID needed by the previous read.
Reverse the answers to recover their original order.

When coordinates stay fixed and the reads cover a connected range, partition
once at all endpoints and overwrite summary slots. Read-only reject counts
use native range counting with no slices.

To estimate reuse, project each requested interval back onto original
coordinates. Subtract all positive length changes so far from the low end
and add all shrinkage to the high end. Every surviving item's shift is
a subset sum of these changes. The union, clipped to the original source,
plus all inserted lengths bounds the distinct input volume from above.
The competitor requires at least 128 saved numeric items or 2,048 saved
bytes per read and edit, with caps of 64 reads and 256 combined operations.

This transfers to exact, associative summaries on known batches. Many edits
can make boundary maintenance quadratic. Saved views can retain a reference
per fragment per read. Cheap native scans, short windows and edits outside
the selected ranges can make planning or its conservative thresholds costly.
