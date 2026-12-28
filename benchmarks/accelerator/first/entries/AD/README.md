# Group repeated keys and search for the leading positions

The first request pays for every decision. There is no training pass. Each job starts with empty tables and discards them on return.

## Choosing the work

An unchanged request with no effective field edit can reuse its whole answer. Otherwise batches below 12 positions run directly. For larger batches the set of current keys also serves as a work list. When missing keys outnumber half the positions, the default is to compute each position directly. The exception is a job with more frames, few changed fields and both the first and middle keys present in the previous set. That observation suggests that building a table could pay off on a later request. A table more than twice the current key count is dropped when rebuilding the work list.

Grouped evaluation computes each missing key once. A second dictionary shares the pure postprocessing of equal raw scores across grouped evaluations. Full output uses a lookup per position, preserving duplicates and order. A single repeated key needs only tuple repetition.

## Field changes

During tracked scoring, each field records the keys that read it. Replacing a field with a different value consumes that field's set of readers. The union of those sets identifies results to discard or refresh. No previous read can change unnoticed, so a deterministic callback that survives follows the same branches.

A key may leave an old subscription behind when it switches branches. That can cause an extra evaluation. The new reads are recorded even if the answer stays equal. Without tracking, any effective change clears the source table. The grouped path skips tracking on the final frame, after changes to more than a third of the fields or when a stable request needs more than half its keys refreshed.

An equal ordered request can keep its ranked answer if every changed final score stays strictly below the previous last winner, before and after the change. A new tie could displace a later position and requires fresh selection.

## Finding the winners

With at least four positions per distinct key on average and at least six positions per requested winner, sort the distinct keys by final score. Consider up to four leading keys. A score owned by a single key can be located directly in the original tuple. For a tied score, search the projected tuple instead, covering every owner even if the tie spans the four-key boundary. Advancing past each match visits occurrences in increasing position order. If the prefix is insufficient, discard it and select from all positions by stable descending sort. A single winner only needs the first maximum.

## Costs and limits

For n positions and d distinct keys, expected grouping work is linear under ordinary hashing, plus callbacks and field subscriptions. Tuple equality can also scan n entries. Each consumed subscription came from a previous read. Memory includes the answers, current keys, retained field subscriptions and distinct raw scores seen on the grouped path during this job. Integer sizes affect hashing and arithmetic costs.

The short ranking path costs O(d log d + n) with at most four forward searches over the sequence, each potentially split across several index calls. Rare high scores can force an additional O(n log n) sort. Cheap callbacks on unique inputs may fail to repay even set construction. Two common keys among otherwise unrelated requests can mislead the overlap test. All thresholds affect work only.

Run `python3 -B -bb check.py` for independent per-position comparisons, including changing read paths, large signed integers, ties and shifts between repeated and mostly distinct requests.
