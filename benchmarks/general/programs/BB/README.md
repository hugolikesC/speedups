# Reusing prefixes across independent settings

An operator repeatedly previews the first few records of an ordered list. A control can affect many records scattered through the list. When one control changes, previously computed values for other groups can remain in place.

## Jobs

`cases(seed)` supplies four jobs. Each payload is `(operation, records, requests)`. Records are fixed `(group, value)` pairs. A request `(settings, n)` asks for the first n results in record order, using the integer setting at each record's group index. Groups are nonnegative indices into every settings tuple. The full answer is a tuple of these reply tuples.

| Job | Input and result |
|---|---|
| Warehouse | For each order, divide its unit count by the supplier's positive carton size. Return full cartons and loose units. |
| Factory log | For each shift's bytes, count the selected event code (0 to 255) for that machine family. The operator expands the log after changing a filter. |
| Catalog | Preview ASCII titles with a width of at least three per section. Replace an overflowing suffix with three dots within the limit. |
| Diagnostic scan | Count events as in the factory log, advancing every family to a new code on every request. |

For example, changing the carton size in a short preview must also affect the unseen orders when the preview expands.

```python
from trial import direct, strong, optimized

orders = ((0, 13), (1, 8), (0, 19))
requests = (((6, 4), 3), ((5, 4), 1), ((5, 4), 3))
job = ("pack", orders, requests)
assert direct(job) == strong(job) == optimized(job) == (
    ((2, 1), (2, 0), (3, 1)),
    ((2, 3),),
    ((2, 3), (2, 0), (3, 4)),
)
```

## Methods

- `direct` evaluates each requested record with the operation's ordinary Python function.
- `strong` keeps a dictionary per record. Each distinct requested record and setting pair is evaluated once. Every visit still performs a lookup.
- `optimized` indexes the positions of each group in ascending order. Each group and setting has a lazily extended vector of results. A separate flat view records the active setting and how many group positions are valid from the front.

A global prefix intersects each group's positions in a prefix. If the setting matches and the next uncovered position is outside the request, the whole group is valid. Otherwise binary search locates the local end. A changed setting resets the valid length to zero. Copy already known answers into uncovered positions and evaluate only the missing tail. Shortening an unchanged view keeps its longer certificate. The flat view can contain stale entries beyond a certificate, but none are returned without repair.

After an earlier request, a profile with entirely unseen settings across all represented groups takes the direct path without altering the view. An immediate repeat is admitted. Alternating novel profiles can repeatedly bypass the cache. The rule uses only current settings and retained state.

## Costs and limits

For N records and E returned items, all methods materialize E results. The record dictionaries use O(N + D) space for D distinct visited record and setting pairs. The group method indexes N positions once and uses O(N + D) auxiliary space, excluding returned tuples and result sizes. Both the novelty and coverage passes visit at most G distinct groups each. Comparing a profile with the last skipped one can also scan the settings tuple. A group needing repair adds O(log(N + 1)) search work plus one view write per restored or newly evaluated position. Count callback costs separately, including all records on bypassed requests. Each job starts cold.

The method requires fixed record order and a complete setting for each record's varying dependencies. It suits repeated controls with limited choices. Dense changes, cheap evaluations, many small groups or continuously new settings can favor direct computation. Retained vectors can grow with the number of distinct settings in a job.

Run `python3 -B check.py` here with Python 3.10 or later. It checks full replies, data types, deterministic inputs, empty and irregular prefixes, changes to hidden tails and saved results.
