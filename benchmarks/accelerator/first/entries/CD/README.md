# Stable top k with many tied scores

Every call starts empty. A score can depend on an item alone or on the fields it reads. Ranking always uses the final value after the second callback. Positions with equal values keep their input order. With k zero the caller gets the values themselves.

## A lower bound from the current frame

For a short list of winners in a large frame, take regularly spaced entries from the **already computed** final values. The stride is the largest power of two no greater than sqrt(n/k), where n is the frame length. This leaves at least k entries in the sample. Its kth largest value is a safe lower bound because at least k real positions already reach it.

Only positions strictly above that bound need sorting. If fewer than k qualify, fill the remaining places from the first occurrences of the bound. Each search resumes just past the previous match. No lower value can win. If the sample already contains k copies of the global maximum, only those occurrence searches are needed after checking the maximum.

For example, the checks use 128 positions with two high scores at 5 and 17 and a tie everywhere else. For k of four the stride is four. Both high scores miss the sample, yet the full comparison against the bound finds both. The resulting positions are 5, 17, 0 and 1.

The selector handles one winner with the first occurrence of the maximum. It uses a stable full sort on small frames or large requests and can return the first k positions immediately after confirming a constant frame.

## Repeated frames and sparse edits

A single frame needs no field subscriptions. Small batches run through both callbacks directly. Larger batches examine the distinct inputs of each stage separately and share evaluations when at most half are distinct.

With multiple frames, the job keeps final results by source key and projections by raw score. A read registers the source key under that field. An effective field change evicts every registered result before evaluation. Unchanged reads force the same branch decisions. A stale registration left after a branch switch can cause an extra eviction. Recomputing always registers the new reads, even if the final value stays the same.

When the item sequence is equal, the previous winners remain exact if every changed result stays strictly outside the old winning positions both before and after the edit. A score equal to the cutoff qualifies as outside only if the source first occurs after the last winner.

For a small ranking with up to three affected keys, a second check can repair the order. It sorts the prior winners together with at most the first k positions of each affected key reaching the old cutoff. Later copies already have k earlier equals. Unaffected outsiders still trail the old last winner. The repair is sufficient only if its new last winner ranks at least as high as the old boundary, including the position tie break. Otherwise selection starts over. For example, a declining leader may tie at position 7 while a previously excluded equal at position 3 deserves its place.

## Costs and limits

For sample size s and h values above the bound, selection costs O(n + s log s + h log h) with linear temporary space. A regular pattern can place low scores at every sampled position, leaving almost the entire frame to sort. Sparse repair scans the tuple at most three times for occurrences and sorts at most 4k positions. Comparing equal frames can itself require a full scan.

Dictionary costs assume ordinary hashing. Large integers and concentrated hashes can increase costs. Storage within a job includes distinct retained keys, distinct raw values, fields, accumulated read registrations, frame workspace and all replies. Disjoint frames can grow the tables throughout the job. Broad edits can invalidate nearly everything. With cheap callbacks the extra sets, registrations and comparisons can cost more than fresh evaluation.
