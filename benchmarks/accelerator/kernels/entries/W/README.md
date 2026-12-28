# Adaptive evaluation with exact checks after projection

`make(score, post, initial, k, capacity)` creates an online processor. Call
`apply(items, changes)` once per frame. A plain score takes a key. A watched
score also receives a reader for the updated private field dictionary.
The result contains projected integers in input order or, with k specified,
the winning positions in descending value and ascending position order.

## Two independent decisions

The first table maps source keys to final answers. The second maps raw scores
to final answers. Many distinct keys can share a raw score. Conversely, many
different raw scores can produce the same answer without giving a single hit
in the second table. Each stage makes its own choice.

* With storage, try memoization initially. Count actual surviving hits among
  distinct keys separately from duplicates within the batch. At least one hit
  per six distinct keys keeps memoization active.
* After fewer hits, sample up to 96 positions on each of the next five calls
  to that stage. Resume memoization early if at least one in twelve sampled
  distinct keys is cached. Otherwise retry after the five calls.
* Coalesce within a batch if at least an eighth of sampled positions repeat,
  or a partial sample follows an indexed batch with at least a fifth repeats.
  Otherwise evaluate directly. Zero capacity uses only the current sample.

These are heuristics. Neither a sample nor an estimated threshold licenses
reuse. On overflow, retain current hits, evict unused entries and admit new
keys in first occurrence order up to capacity. Only admitted watched scores
need read tracking. Gathering by the original sequence restores duplicates.

## When edits disappear

A changed field invalidates all keys that read it. With unchanged reads,
determinism preserves every branch by induction. All writes precede new
evaluations. Rebuild read links even if the final answer stays equal. For
example, a selector can switch a score from 7 to 8 under a threshold of 10.
The output remains zero, but the next edit to the newly selected field may
raise it to one. The processor never needs to know the threshold.

On an identical retained order with at most half the distinct keys affected,
repair those keys once each. If all final answers agree, return the old tuple.
For ranking, also ignore transitions strictly below the previous kth value
at both endpoints. Such positions cannot displace any winner. Equality at
the boundary requires care because earlier positions win ties. The last
fully ranked vector remains a valid witness for the same winners even if
losers have since changed. Exact vector equality can therefore skip ranking
after a fresh pass too.

This separation of dependency repair from output propagation transfers to a
runtime with pure intermediate steps. Refresh incoming links on reevaluation
and notify consumers only when the observable integer changes.

## Costs and limits

For n positions, C capacity and F fields, each table holds at most C entries.
Retained order and result lengths are bounded by C. Bidirectional links use
at most C times F incidences. Frame storage adds linear space in n plus
invalidation worklists. Under ordinary hashing, a pass costs linear work in
n plus field changes, links visited or rebuilt, callback costs and up to C
entries scanned on eviction. Even checking equal orders can cost n comparisons.

Ranking takes a linear pass when a maximum tie supplies all winners on large
frames. Otherwise a small k can use a heap in O(n log k) work, or a stable
sort costs O(n log n). Sampling may miss periodic reuse. Broad edits, cheap
callbacks, large read sets and short bursts can waste tracing and setup.

Run `python3 -B check.py` for hand cases and reproducible comparisons with
fresh evaluation and an independent position sort.
