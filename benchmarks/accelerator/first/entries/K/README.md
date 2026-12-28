# Expire a result at the first change to a field it read

The input is one complete job. Each frame replaces some integer fields and asks for scores on an ordered tuple of integer keys. A second function transforms each score. The answer contains either all transformed values or the positions of the top k, with earlier positions winning ties. All setup and all reuse live inside one call to `run`.

## Sparse changes

The first frame's replacements take effect immediately. A pass over later edits marks when each field's current value will next change. Equal replacements do not count. This pass needs the supplied schedule in advance. It evaluates no callbacks and never exposes a future value to a score.

Fields with no remaining changes use ordinary dictionary lookup. On the first read of a changing field during a score, the lookup records the earlier of its next change and the deadline seen so far. It also inserts the current integer into the dictionary. Repeated reads during that score take the ordinary lookup path. Removing these temporary entries after the call lets the next key establish its own deadline.

For example, a score might read a switch that changes in frame 4 and a selected quantity that changes in frame 9. The cached answer expires in frame 4. If the switch now selects a different quantity, the next request records that new dependency. No list of subscribers has to be removed from the old quantity.

Before the deadline every recorded read returns the same value. By determinism, the first read, each following branch and the entire result therefore agree. Each cached key needs at most one scheduled removal. A key that reads only fixed values remains valid for the entire job. Equal raw scores can share the post function across keys and frames.

Unchanged requests with no expirations can reuse the previous reply. For a ranking, equal transformed sequences also give the same ranking. Stable descending sorting preserves position order on ties.

## When tracking is unnecessary or costly

A single frame or a job replacing at least half the field slots on average after the first frame uses a simpler batch path. Small batches compute directly. At 16 or more entries the path checks for duplicates in keys and then raw scores. It groups a stage if at least a quarter of its calls can be avoided and restores the original positions afterward. These thresholds are heuristics. All paths give the same values.

The schedule costs linear work in the number of frames and supplied edits. Expected dictionary work is linear in requests, evaluated reads and scheduled removals. Sorting a frame of n items costs at most O(n log n) comparisons. Storage includes the fields, schedule, distinct cached keys and raw scores, the largest batch and the returned tuples. Integer sizes also affect costs.

Tracking can lose when keys seldom recur, callbacks are cheap or one popular field changes every frame in an otherwise large fixed dictionary. Broad updates to irrelevant fields can select the batch path even when most answers survive. The grouping checks also cost work if all values differ.

Run `python3 -B -bb check.py` to compare complete replies against fresh per-position evaluation and a full positional sort.
