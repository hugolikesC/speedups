# Reusing intermediate scores across short bursts and long scans

The source cache maps a key directly to its final value. A separate cache maps
each intermediate integer to its post result. A frame evaluates score once per
distinct missing source. If those evaluations yield m integers with d distinct
values and h of those values already cached, a fully grouped pass makes d − h
post calls. The source cache stores no intermediate keys. Both caches start
empty and belong to one stream.

## When to group

With positive capacity, a grouped pass over more than 24 intermediate values
that saves fewer than one call in 16 admits at most eight new post entries.
For up to seven subsequent large batches a rotating sample of at most 18
values checks for duplicates and existing entries. Either signal restores
grouping immediately. Otherwise the batch maps post directly, with no new
post cache writes. The next large batch after seven skips gets a full check.
A missed opportunity costs extra pure calls. Small batches always group.
Capacity zero keeps all grouping local to the frame.

Both caches remove hits from an eviction set before selecting victims. When
full, a batch normally replaces at most a quarter of the capacity, rounded
down with a minimum of one. If eligible victims run out, surviving entries
become eligible for a later batch. Admission takes a spaced sample of misses
when room is limited. A post batch of at most eight values can get immediate
protection if even counting the entire burst would keep the protected count
within half the budget. This lets a first occurrence survive a long gap.

The sweep check starts with three scores, then processes 20 batches of 49
new source keys each. Three further new keys yield the original scores in
reverse order. At capacities 8 and 17 the check verifies all three entries
stay protected throughout. The last batch therefore needs zero post calls
where a source-only memo would need three. This is a specific example.
A stream of unrelated short bursts can keep stale entries protected.
Periodic data can evade the probe, and an expensive rare repeat may be
recomputed. Cheap callbacks can cost less than even the sampling overhead.

## Exactness and cost

A watched stream copies its fields and indexes retained sources by the fields
actually read. It drops every reader of a changed value before evaluating the
frame. A surviving computation must make the same reads by induction on the
answers to its previous reads. New computations can follow new branches.
The transferable optimization is to decide admission before invoking score.
Only sources with reserved slots pay to record reads and register dependencies.
Changes never invalidate the pure post function of an integer.

Gathering in input order restores duplicates and produces an immutable tuple.
Ranking uses first maximum, stable largest selection or stable reverse sorting
over increasing positions, so ties favor the earliest position.

For n positions and capacity C, grouping and gathering take expected O(n)
work under ordinary hashing, plus callbacks, dependency maintenance and
occasional O(C) cache maintenance. Ranking adds O(n) for one winner,
O(n log k) for a small heap or O(n log n) for sorting. Changes cost a scan of
replacements and affected reader lists. Deleting or registering a source
visits its distinct dependencies. Hash collisions and large integer costs
can raise these bounds. With F fields and D live source-to-field edges,
persistent storage is O(C + F + D) logical entries with D at most C times F.
Python sets can retain space from earlier occupancy up to O(CF) for readers.
Temporary space is O(n + C + F) beyond those indexes and callback storage.
No ordered frame is kept.
