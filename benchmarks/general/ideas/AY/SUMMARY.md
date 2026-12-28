# Sharing one computed prefix across different request lengths

A warehouse dashboard asks for eight days of stock levels. A planner asks for 32 days from the same inventory snapshot. Each day starts with the previous balance, applies a scheduled change and clips the result to the storage limits. Both readers need the same first eight days. The planner can resume from the balance on day eight. If the dashboard asks again, it can receive its original tuple.

## What the cache keeps

The online cache looks up the immutable input object before parsing it. Comparing object identity avoids hashing the contents or building a key for each length. A strong reference keeps the input alive. The first nonempty request pays for preparation and every step it needs. Its entry holds the prepared data and the reply itself.

The cache keeps up to two replies per input. For a longer reply it builds a tuple from the longest reply and the new values. The old tuple becomes the alternate. A request matching either length returns that tuple. Any other shorter request takes a slice of the longest tuple and replaces the alternate. Earlier replies remain valid because the cache never edits a tuple.

This works when a shorter reply always equals the beginning of a longer one. The prepared data, index and previous value must suffice to compute the next value. Preparation and each step must be pure and deterministic. Calls are sequential, with fixed settings and immutable results. Only values and order matter to callers. Clipping a line to a narrower viewport qualifies. Rescaling it to fit changes earlier pixels and breaks the rule.

## Warm-up and maintenance

By default the cache scans up to five entries. New inputs enter on probation. A hit moves an entry to the most recent position and protects it from eviction. Up to three entries have protection. Promoting another demotes the least recently used protected entry. When full, the cache evicts the oldest probationary entry on a miss. After 20 consecutive eligible misses it releases one protected entry if available.

Inputs over 128 bytes and replies over 96 items bypass the cache. Both lookup and list shifts grow with capacity. The cache retains at most 955 tuple positions between calls. Memory also depends on the sizes of inputs, plans and values, plus any replies callers keep.

## What the checks show

While one input stays resident, eligible requests require one preparation and as many steps as the greatest requested length. Only the longest reply is ever extended. Each extension still copies references to the old values into a flat tuple. In `experiment.py`, requesting lengths 1 through 64 in order took 64 steps versus 2,080 for direct computation. Both wrote 2,080 tuple positions.

In another test, 40 requests for two shared inputs returned 1,384 values per application. Direct evaluation made 40 preparations and 1,384 step calls. A least recently used cache of ten complete replies keyed by contents and length made 20 preparations and 664 calls. The prefix cache made two preparations and 152 calls. All methods returned the same ordered values.

Those requests also cost the prefix cache 77 identity comparisons and 78 list slot writes. It wrote 784 tuple positions against 664 for the complete reply cache. The relative costs of callbacks, copying and bookkeeping determine which approach pays. Fresh equal copies defeat identity lookup. Across 24 such requests the prefix cache made all 960 direct step calls while the content cache made 80.

## When all requests arrive together

The batch version in `trial.py` groups requests by source, computes the longest requested prefix once and slices each distinct shorter reply once. It restores request order, including duplicates. The programs calculate caret columns in tabbed text, project daily inventory and draw clipped raster lines. The adverse case asks for one length per label. Exact memoization already captures that reuse, so finding each maximum adds work.
