# Reading short affine schedules

The reader starts with a fixed buffer for sixteen state entries. Their count determines the shape of every matrix. Each matrix needs one opening bracket plus one per row. If the remaining bytes cannot fit two minimal matrices, the reader tries one without counting brackets. Otherwise it counts openings to size the output. It still verifies every delimiter and dimension.

Schedules with at most two rows use one object for the numbers and both layers of slice headers. Larger schedules use three bounded arrays. Slice capacities stop at row and matrix boundaries, so appends cannot overwrite adjacent results.

A single digit and its delimiter can be consumed together. The longer path handles negative zero, allows only JSON whitespace between tokens and rejects a seventeenth digit before multiplication. Sixteen digits fit in a signed 64-bit integer. Field limits apply separately. Files over 128 KiB are rejected.
