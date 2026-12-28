# Customer support topics by unresolved ticket count

A support dashboard shows the k topics with the most open tickets. Each
catalog position is a permanent topic ID. A topic becomes active when its
count rises above zero and becomes dormant when its last ticket closes.
Dormant topics remain eligible if the dashboard needs them to fill k places.

## Traffic

The synthetic catalog contains 2,800–4,000 topics. Initially 180–270 have
open tickets. Four to six common topics start with 32–64 each. Sixteen
others have 5–10 each, and the remaining active topics have one or two.

Each of 43–53 reporting windows resolves a sample of open tickets and adds
8–27 new ones. Of the ordinary arrivals, 40% choose from the common topics,
20% from the next sixteen and 40% from the entire catalog. A new product
issue also draws reports for four windows. A shared resolution closes its
remaining tickets nine windows after onset. These are simulated counts,
with no customer information.

Each batch reports the final count of every touched topic once, even if
arrivals and resolutions cancel out. Extra dashboard polls use empty
batches. The generator uses only a local seeded random stream.

## Online ranking

`special(initial, k)` creates an independent board. Each `apply(batch)`
accepts a tuple of distinct ID and replacement score pairs. It commits the
whole update and returns an immutable tuple of k IDs in descending score
order, breaking ties by smaller ID. A poll leaves scores unchanged.

The board keeps every score and a sorted list of up to twice k candidates.
The sort key is the pair of negated score and ID. During a rebuild, only
topics with multiple tickets need sorting if there are enough to fill the
list. Otherwise the board includes every topic, so it also handles arbitrary
signed scores.

The last key kept on a rebuild or trim sets an inclusive bound. The list
contains exactly the keys at or before that bound. Binary search removes
and inserts affected keys while the bound stays fixed throughout a batch.
All omitted topics rank behind every candidate. If fewer than k candidates
survive, the board rebuilds from the updated scores. If the list grows past
twice k, trimming it establishes a new bound. Batches replacing more than
a quarter of the catalog go straight to a rebuild.

## Costs and verification

For n topics and m keys sorted, rebuilding takes O(n + m log(m+1)) work.
A batch of b replacements takes O(b) to inspect. Each candidate change
can shift O(k + b) list entries. Forming a fresh answer costs O(k).
Polls return the saved tuple. Rebuilds can recur if popular topics lose
ground together. Each board retains O(n) space.

Run `python3 -B check.py` here with Python 3.10 or newer. The checks compare
every reply against a stable full sort and retain answers across edits
and independent instances. They cover ties, full replacement, negative
scores, both score limits and both extremes of k.
