# Tracking field reads only for repeated blocks

A job supplies all frames up front. Before scoring a frame, the evaluator checks which aligned blocks of up to 128 items recur in the next one. A different first item rules out a block immediately. Saving a block requires equality of its complete item tuple, including its length. The lookahead never runs a callback or applies a future change.

A new batch with no shared blocks uses ordinary dictionary reads and a pair of maps. Each watched call gets its own bound lookup method. A single short unranked batch skips cache setup entirely.

## When a block repeats

Each watched block worth saving gets an initially empty dictionary. Its first lookup of each field copies the current integer from the main dictionary. Repeated reads by any item in the block then use ordinary dictionary hits. The dictionary records the union of observed fields, without a list for each position.

At the next frame, changes take effect first. Validation walks the smaller of the change list and the saved dictionary. A change outside that dictionary is irrelevant. If all observed values still agree, each deterministic calculation follows the same branches and makes the same reads in order. Its final value must agree too. Plain scores require only item equality.

For example, a selector can change from one bin to another holding the same count. The selector was read, so the block runs again and records the new bin if needed for another frame. Even when all final integers agree and the old reply can be returned, the fresh dependencies replace the old ones.

## Sharing within a calculation

The first 16 items or raw scores can suggest substantial repetition. At most six distinct values in that sample can trigger grouping. For batches of 24 to 2048 items, grouping computes each distinct input once and expands results in position order. With at least 32 score results, the evaluator can instead share the final transformation by raw integer, including across field changes. Both forms of sharing can apply together. The final transformation depends only on that integer. Its job-local dictionary clears after 256 entries on the next miss. A uniform prefix justifies repeating one answer only after the entire sequence checks equal.

Full answers retain every position. For one winner the first maximum wins. Otherwise a stable descending sort of the position indices retains the original order within ties.

## Costs and limits

For a frame of n positions, comparisons, temporary score storage and assembly take linear work or space, assuming ordinary hash costs and fixed-size integers. Callback work, applying changes and checking saved reads are additional. Ranking costs up to O(n log n). Besides the fields and replies, saved blocks need one value per retained position and one entry per distinct field read in each retained block. Many blocks reading many fields can make this expensive.

A one-position shift can erase all block matches. A frequently changing field shared by all blocks can force every score to run again. A repetitive prefix followed by unique values can trigger unnecessary tables, and storing raw results can cost more than a cheap transformation. The block and sample sizes are heuristics. Every reuse decision still requires exact equality.
