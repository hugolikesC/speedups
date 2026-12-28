# Counting overlapping windows with one scan of the shared data

A grayscale image has 256 rows of 512 pixels. An editor needs the number of background pixels in each band of 224 consecutive rows, moving down one row at a time. There are 33 answers. Rows 33 through 224 belong to every band. Combine one count for that region with counts from the outer rows to recover every answer in order.

In `experiment.py`, the direct baseline called the built-in counter once per band. Its 33 calls covered 3,784,704 pixels in total. Splitting the image into 32 rows above the common middle, one middle region and 32 rows below it took 65 calls covering 131,072 pixels. All 33 answers matched. The second method also performed 65 additions and 33 subtractions. The pixel totals measure requested interval lengths. Hardware may process several pixels per instruction.

## Which boundaries matter

Start with an ordered sequence of offsets dividing one immutable snapshot into n bins. A bin includes its first position and excludes its end. Equal offsets allow empty bins. For a width of w bins there are q = n − w + 1 windows. Number boundaries from zero. Starts use indices 0 through q − 1 and ends use w through n.

Keep every boundary used by either group. When w exceeds q, drop every boundary strictly between the last start and the first end. No answer splits that middle region. Each end now lies exactly r positions after its start, where r is the smaller of w and q.

Count each gap between retained boundaries. Starting at zero, add the gap counts to form prefix sums. Subtract the total at each start from the total at its end. This cancels everything before the window. Two iterators reading the same totals r positions apart emit every result in request order. The construction guarantees q + r − 1 gap calls covering the full span once.

## What sharing costs

Both paths use built-in iteration and write q answers. The shared path needs r gaps before the first answer and buffers up to r + 1 pending totals plus iterator storage. For wide windows it also copies q end references from a tuple of offsets. The caller gets the full list. No index survives the batch. If offsets are missing, building them from events costs another pass and storage for the boundaries.

The avoided scans must cover the extra calls, arithmetic and allocation. For bins of equal length g, the direct calls cover (w − 1)(q − 1)g extra units. For irregular bins, move both outer boundaries inward by j bins. For 1 ≤ j < r, at least j + 1 windows cover each point inside the remaining span. Its length times j bounds repeated work from below. Sampling two such spans can miss heavy overlap near an edge. Share the scan if the estimated saving per answer exceeds the caller’s threshold. This test takes constant work. Identical windows can share a single count.

In the example with a one-byte step, 63 two-byte windows took 63 direct calls covering 126 bytes. Sharing would cover 64 bytes but require 64 calls and 127 arithmetic operations. The example policy chose direct evaluation. An existing index can also make direct queries cheap.

## Where the rule holds

Counts of newline characters in log chunks and alarms in uneven time bins both add across cuts. The score must be pure, additive and integer-valued, with zero for an empty span. A two-character match can straddle a boundary and vanish from both counts. Rounded sums can change when regrouped. Keep the search key fixed. Callers must supply the queue up front and cannot depend on callback side effects.

The test programs in `trial.py` ask for line breaks across document fragments, net stock changes over calendar periods and peak audio levels across frames. They use several widths. When every window shares a middle, they extend its value to the left and build separate aggregates on the right. Taking the larger of the two peaks needs no subtraction. An adverse document workload uses short selections with no common middle and exercises the fallback.
