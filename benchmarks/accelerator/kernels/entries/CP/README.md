# Delaying a dependency index across changing workloads

A short stream of unrelated frames may never use a reverse dependency
index twice. The processor first saves an immutable sequence of keys and
their final values. With no field changes, equal keys in the same positions
allow immediate reply reuse. When at most one position in sixteen changes
(with a minimum allowance of one), it copies the values and evaluates only
those edits. Duplicate-heavy direct evaluations can also use a temporary
dictionary within the frame.

## When to build and when to retire

For requests that still need work, two promising transitions trigger the
persistent index. The policy checks three positions for membership in the
previous input and prefers updates to at most half the fields, allowing
one field even on small streams. These are scheduling heuristics. Every
returned value must still pass the exact checks below.

A watched stream with only reorders can import the old values without
recording any reads. The first real field change discards all such entries
and begins tracing. Each new evaluation then records the distinct fields
it read and subscribes its key to each field. If none of those fields
changes, a deterministic callback makes the same decisions and reads the
same values. Otherwise the processor removes the old subscriptions before
evaluating that key again. New branches can subscribe to different fields.
A separate dictionary maps raw scores to final values.

A mostly unrelated frame, one with too many distinct keys, or an edit
invalidating over three quarters of the index gets one direct evaluation
without displacing the old index. A second consecutive disruption retires
it. Empty inputs clear the saved state. A large reader set can trigger
the bypass by its size alone, before copying its members.

The transferable part is the **field values saved across a bypass**.
Keep each affected field's value at the indexed frame. On the next call,
combine the two sets of replacements, removing fields that returned to
their old values. For example, a temporary change to a widely read mode
can be undone without revisiting its subscribers. Any changes that remain
still invalidate their readers before reuse. This works because each
answer depends only on the current inputs and fields.

## Ordering and costs

Ranking uses the final values at the original positions. A previous top
list remains valid when every changed position was and stays behind the
old cutoff. At equal scores the lower position wins. Otherwise the code
uses a fresh stable selection or sort. Repeated keys occupy separate
positions even when their values come from one lookup.

With capacity C and F fields, the snapshots and two caches use O(C)
entries each. Subscriptions take at most O(CF) memberships and field
storage takes O(F). Frames longer than C can retain a sequence of at most
C distinct keys when possible. Expansion and ranking then run afresh.
At zero capacity only the field state persists.

For N positions, comparing, copying or gathering a frame can take O(N)
work even with few new evaluations. Index updates also visit changed
fields, affected subscriptions and any links removed during eviction.
A fresh ranking costs up to O(N log N) comparisons. Hash operations assume
ordinary expected dictionary costs. A poor sample, frequent shifts between
workloads or very cheap callbacks can make the extra passes wasteful.

Run `python3 -B check.py` to compare with direct calculations and sorting.
Checks include full rewrites, sparse edits, repeated frames, changes that
redirect later reads, duplicate keys, temporary reversions, capacity
limits, saved answers and integers beyond machine width.
