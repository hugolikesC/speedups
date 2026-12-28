# Choosing animation previews for a screening

An animation studio has a limited number of render lanes. Each revision
of the plan asks which shots to start now for a screening in 30 minutes.
The reply is the ordered tuple of selected shot IDs. Revisions reconsider
the same dispatch decision, so selecting a shot does not remove it from
the next queue.

## From a layer edit to a dispatch order

A background layer takes its remaining frame count times its estimated
seconds per frame. A scene needs its base layer and sometimes an overlay.
The two bake in parallel. Foreground drawing can also start immediately.
Compositing begins when the foreground and all required layers are ready.
The model assumes enough separate background capacity for those estimates
to hold across shots sharing a scene.

The nested queries first compute layer durations, then scene readiness,
then shot completion times. A scene asks about its current layers by ID.
Switching to an equally slow overlay leaves today's estimate unchanged
but changes which future edits matter. Several shots can share a scene.
The query numbers follow this dependency order with three levels.

The map stage adds 60 seconds for encoding and rounds up to the next
five-minute delivery, including an exact boundary. The next stage gives
deliveries 1 through 6 their own number as a priority and negates later
numbers. This starts the least flexible on-time jobs first. Spare lanes
go to the earliest late jobs. For example, delivery 6 precedes 5, and
both precede 7. Equal deliveries retain queue order. The top positions
index the current queue to recover shot IDs.

## Input and costs

The setup contains a positive lane count and three tuples of records.
Their zero-based positions are IDs.

| Record | Fields in order |
| --- | --- |
| Layer | Remaining frames, seconds per frame |
| Scene | Base layer ID, optional overlay layer ID or `None` |
| Shot | Scene ID, frame count, drawing seconds per frame, compositing seconds per frame |

Each planning frame contains layer, scene and shot edits followed by a
queue of distinct shot IDs covering at least the lane count. Edits are
pairs of an existing ID and its replacement record, at most once per ID.
They all apply before selection. References must be valid. Counts and
rates are nonnegative integers. All query inputs and results must fit
the integer limit of 10 to the power 18.

The local stream keeps a running queue with individual revisions.
Turnover replaces much of the work and reorders the queue. The ordinary
Python solution rebuilds the small layer and scene tables once per plan
and uses a stable sort. The integrated version packs records into scalar
inputs and can reuse both shared background estimates and repeated
delivery calculations. Packing edits, tracking dependencies and ranking
can cost more than this arithmetic, especially after broad revisions.
