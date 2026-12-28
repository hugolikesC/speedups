# Share final answers and track only requested fields

Each job starts with an empty dictionary of final answers. Mapping its lookup over a frame preserves positions and duplicates. A missing item runs both callbacks and stores the result, so an exact repeat can skip both stages even after other frames intervene.

A watched job records replacements before scoring. The first read that needs an original field loads the initial pairs and reapplies the overrides. A job that only reads replaced fields never builds that full dictionary. A backward check of trailing change lists finds the final edit. From that frame onward a new score needs no dependency bookkeeping.

## Conditional reads

The first read of a field creates a bucket if needed. Each entry maps a subscribing item to the same list of field names shared by all its subscriptions. A repeated read adds no edge. The processor discards the reader when the score returns.

An effective edit removes its subscribers from the answer dictionary and all their other buckets. Overlapping edits therefore invalidate each answer once. With all recorded reads unchanged, a deterministic callback follows the same branches and produces the same value. A miss records the new branch even when the output stays equal. The first six-frame watched example in the hand checks needs five fills per run for 18 positions. Switching between equal fields still moves the subscription.

## Ordering and cost

Equal item tuples can replay the last reply if no entry was removed. Equal score tuples also preserve the complete ranking. For heavy duplication, the processor checks whether the maximum fills all requested places. If so, successive searches for that value resume after the last match and preserve position order. Otherwise a stable descending sort handles all ties. The cache size only decides whether to try the shortcut.

With ordinary hashing, a fresh frame costs linear work in positions plus misses, field reads and changes. Removing subscriptions costs work proportional to the removed edges, with possible extra scans of vacant dictionary slots. A full ranking adds up to O(n log n) work for n positions. The job retains distinct answers, fields, subscriptions, the previous frame and all requested replies.

Distinct cheap inputs pay for dictionary misses without reuse. A field read by every item can invalidate the entire cache on each edit. Even one untouched field read can require loading a large initial mapping. A rare maximum may also leave the full sort necessary after the extra scan.
