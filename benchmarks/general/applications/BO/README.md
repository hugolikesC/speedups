# Delivery rounds ranked by forecast lateness

A regional dispatch desk can review only a limited number of delivery rounds after each forecast update. A round has a fixed positional ID. Its score is the forecast finish time minus the promised finish time in whole minutes. Positive scores mean late, zero means exactly on time and negative scores mean time to spare. The desk reviews the highest scores first, breaking ties by smaller ID.

## Traffic

`cases(seed)` creates a single review job. It returns the initial score tuple, the number of review places and 20 ordered batches. Each batch replaces the scores of distinct IDs. Apply all replacements before reporting the full ordered tuple of leading IDs. An empty batch still requests an answer.

The synthetic network has 28 to 33 depots, each with 64 to 88 rounds. The pooled review capacity is four places per depot, with no depot quotas. A round has an initial schedule margin of 10 to 40 minutes. Its forecast combines the depot departure delay, local travel variation and occasional detours.

A regional replan replaces every estimate on each fourth update. Two refreshes receive no new data. Other updates cover roughly half to five sixths of the depots, each blending the latest local delay with its previous estimate. The ranker sees the initial scores, the review capacity and one batch at a time.

## Manual ranking

`special(initial, k)` copies the scores once. Its `apply(batch)` method records the replacements and scans IDs in ascending order. It groups rounds that are late or exactly on time by their minute scores. Visiting the minute groups in descending order gives the required order, including ties. If fewer than k rounds qualify, a second pass groups the remaining rounds by minutes early. The method accepts arbitrary legal integer scores. It reuses the last immutable reply on empty batches after the first answer.

For example, with three review places, equal scores of 12 for IDs 9 and 2 put 2 before 9. If all other rounds are early and ID 5 alone is one minute early, the order is 2, 9, 5.

For n rounds, u assignments and d distinct scores grouped, the expected work is O(u + n + d log d) with O(n) storage. The scan costs remain even for one replacement. Widely dispersed scores can leave nearly as many groups as rounds. The example covers queue ranking and excludes route planning and the effects of interventions.

Run `python3 -B check.py` with Python 3.10 or later. It compares every answer with stable full sorting, interleaves independent instances and rechecks saved replies. Cases include both seeds, empty batches, tied cutoffs, full replacements, score limits and capacities of one and the entire network.
