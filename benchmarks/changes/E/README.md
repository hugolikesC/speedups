# Adaptive incremental evaluation

**Failed correctness.** This frozen experimental method can show a stale
value after an edit, detail view and panel refresh. See the [four frames](../check_dashboard.py)
and [explanation](../README.md#later-failure-of-e). Do not rely on its results.

`candidate.run(evaluate, initial, frames)` yields a fresh list per frame. Supply a complete edit dictionary and an ordered list of request IDs in each frame. A deletion uses `None`. The evaluator must be deterministic and depend exclusively on the request and the results of positional `read(key)` calls. The implementation uses Python 3.10+ and the standard library.

## Intended reuse rule

Each indexed evaluation registers its request under every key it reads, including absent keys. A real edit removes the cached results of all registered readers before requests run. If all previous reads still agree, determinism forces the same next read at each step and ultimately the same answer. A branch change therefore triggers a new trace. Obsolete registrations can cause extra invalidations. The index is periodically rebuilt to limit their accumulation.

For repeated request lists, a private output copy supports sparse repairs. Untracked positions are refreshed before reuse. Duplicates retain their positions. The caller can freely modify a yielded list.

## When tracking pauses

On a large cold batch, disjoint groups of real requests measure direct and indexed costs. Their ratio sets a rough threshold for the fraction of answers worth replacing. A small trial can instead count reads and time the batch. The policy also observes how many requests an edit affects, whether a widely read key changes repeatedly and whether request IDs recur.

During dense changes the policy can stop indexing misses for up to 32 passes through the bypass path. It can resume earlier when the edit pattern or batch size changes. Valid survivors may still serve queries. No timing or sampling decision certifies an answer.

Timing noise, changing demand and unrepresentative samples can lead to poor choices. Direct execution can be faster for cheap queries, short streams or rapid turnover. Memory includes a state copy, cached answers, dependency links and recent request layouts. Finding edits in an untracked source is outside this interface.

## Check locally

Run `python3 -B check.py` in this directory. The independent reference applies each edit and evaluates every request. Generated cases cover changing branches, repeated reads, missing keys, type changes, duplicate IDs, empty frames, dense churn, interleaved runs and ownership of input and output lists.
