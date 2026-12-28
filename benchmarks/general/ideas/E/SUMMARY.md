# Skipping overwritten work with backward liveness analysis

A script composites ten layers into a strip of 64 pixels. The last layer paints pixels 24 through 55 with opaque colors. Earlier layers can skip those pixels even though the caller wants the full strip. A blend would need the previous colors. The layer descriptions determine which samples to read.

## Plan backward and run forward

Give each state slot a bit in an integer mask. Initially, only the requested slots are live. Walk backward through a stable, indexable list of jobs. Intersect each job’s possible writes with the live set. An empty intersection proves the job can be skipped. Otherwise record the required outputs, remove them from the live set and add the old slots needed to compute them. When no slots remain live, discard the earlier prefix.

Replay retained jobs in their original order. A partial job receives a mask selecting which outputs to compute. Consecutive whole jobs share a pair of list indices. Gather results using the original request list to preserve order and duplicates.

Only requested final values may be observed. Every job must succeed, preserve slots outside its declared writes and have no external effects. For the same declared inputs, a job must reproduce the full result on every selected slot, even when run partially. These conditions carry agreement on live values forward one job at a time.

Listing extra inputs is safe. Omitting one can change an answer. A job that sets a price only if a flag is true must list the flag and the old price. If the flag is false, dropping an earlier write could expose the wrong value.

## What a single call costs

Use this when jobs can describe dependencies cheaply before execution. There is no warm-up or persistent index. Each call packs the request mask, inspects jobs, stores a plan and replays it. Developers must update the read and write rules as jobs change. Large slot numbers increase mask size. Scattered selections can require a bit lookup per output.

The planner spends one of four initial credits per inspection. Skipping or narrowing a job adds four, capped at eight. It declines cuts below one eighth of a job’s outputs. With enough cuts, it can inspect every job. If credits run out while slots remain live, the entire unexamined prefix runs. In one test, it ran all 24 additions because the four needed ones came last.

## What the examples show

For the strip in `experiment.py`, direct execution calculated 420 pixel values from 16 sample bytes each. Skipping only whole jobs left 264 calculations. The bounded planner ran five jobs and calculated 84 values, consuming 1,344 of the original 6,720 sample bytes. It inspected ten write masks, requested five input masks and saved five spans.

A route calculation used 15 rows of 64 lanes. Each lane adds a toll to the minimum prior cost in that lane or its neighbors, repeating edge values. For one central destination, the planner evaluated 225 of 960 cells, reading 675 predecessor values against 2,880 for direct execution. Asking for every destination kept all 960 cells and added four inspections. All requested results matched direct execution in these examples. The counts depend on job order and the requests.

## Finding irrelevant ranges in sums

The programs in `trial.py` use a different test for batches of exact integer sums. Sort the endpoints of signed ranges and track the net weight for each answer. A span can be skipped when every answer gives it zero weight. Cancellation between different answers would be unsound. A running total over the remaining spans supplies range sums by subtraction.

Three applications measure changes in rolling audio energy, HTML export size after booklet edits and trip length after rerouting trail segments. The trail calculation accounts separately for links between segments. The adverse case uses overlapping smoothing filters. When nearly every sample still matters, sorting the endpoints can cost more than the work saved.
