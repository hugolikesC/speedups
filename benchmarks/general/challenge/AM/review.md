# Online indexing when several versions stay active

**The one-resident policy is sensitive to interleaving.** In the paired
meter job, equal-width requests for different versions cancel one another's
credit. The single resident never admits either version, even if the pairs
continue indefinitely. Yet every interval is more than half a meter long.
A separate budget of one meter length per version buys both prefix indexes
on their respective second requests. This costs two scans, two builds and
158 indexed replies for 160 requests. For seeds 1 and 2, the respective
interval volumes were 77,192 and 63,460 entries. The competitor scanned
716 and 886 entries directly and indexed 1,274 and 1,076 entries.
The submitted build-on-reuse control also handles this case.

The competitor charges each version independently, in request order.
It spends interval or suffix length for sums or event queries. Once spending
exceeds the source length, it retains prefix totals or last positions.
Short previews can remain unindexed even after several requests. This
transfers to jobs with several revisited snapshots and cheap version IDs.

For walks of 0–255 steps, write the count as 16h + l. Store powers 0–15
and the multiples of 16 through 240. Two indexed transitions suffice.
For n ≤ 256, byte translation composes successor maps in bulk. Only the
translation keys need padding because all reachable vertices are valid.
The larger case uses ordinary integer indexing. Each build computes 29
new rows of n entries. Admission budgets of 256 + 2n and 30n steps
respectively are heuristics.

The tradeoff is memory. Two slots per version plus all admitted indexes
remain live until return, including 29 extra rows per admitted large graph.
The one-resident method can be preferable under a hard space limit or
many short-lived versions. A suffix can also match immediately, so charging
its full length can overestimate demand. Walk comparisons change both
admission and representation. They cannot isolate either effect.

Run `python3 -B check.py path/to/trial.py` to compare complete typed answers
on both seeds, replay reversed requests and check all supported walk lengths.
