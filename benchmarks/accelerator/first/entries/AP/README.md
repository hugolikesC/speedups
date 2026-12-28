# Reuse a complete score sequence after an interruption

A timetable filter might map different trip codes to the same sequence of delay bands. If that sequence recurs after a burst of other requests, every later calculation still has the same input. The job can reuse the entire answer, including ranked positions.

## What pays for setup

A single batch shorter than 16 positions uses a direct loop or resolves a tie immediately. Larger jobs make independent decisions for scoring and postprocessing. Each stage can map directly or look up exact integer keys and compute missing values on demand.

A sample of at most 32 keys from the ends suggests using the table when at least a third are repeats. Two hits among the first, middle and last positions can also activate an existing table. A direct pass in a multi-frame job saves references to its keys and values. The stage indexes those pairs only if a later batch shares an endpoint with the corresponding eight-key end region and the old batch is at most twice as long. These guesses affect work only. A lookup always requires the exact key.

## Why replay is safe

Two dictionaries use length and three positions to locate possible earlier batches. A hit requires equality of the complete ordered tuple. The first dictionary matches items and the second matches raw scores. Unrelated bursts with other lookup keys leave those answers available.

Any effective field change clears all saved item answers, source lookups and pending source pairs before scoring, even on an empty frame. This covers conditional and repeated reads. The score dictionary and the postprocessing table survive because post depends only on the raw integer. All state belongs to one job.

Equal items or equal raw scores imply a tie, so a ranked request can take the first k positions immediately. For small k, if enough final values tie for the maximum, successive searches resume just past the previous winner. Otherwise a stable descending sort preserves the earlier position on ties.

## Limits

For n positions, mapping, equality checks and the maximum searches take expected linear work with ordinary hashing and unit integer costs, plus callbacks. Sorting costs O(n log n). Clearing saved entries costs work proportional to the storage released. Their construction is charged to prior frames in this job. Retained storage can grow linearly with total job positions plus field count.

Common endpoints can trigger needless indexing. Different batches with identical sampled positions can also replace each other's saved answers. Changes to unused fields still discard valid source work. Cheap callbacks, very large integers, hash collisions and mostly distinct inputs can favor direct calculation.
