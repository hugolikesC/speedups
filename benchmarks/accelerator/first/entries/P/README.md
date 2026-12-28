# Ranking fresh inputs with a cutoff and shared score buckets

`run(score, post, k, payload)` handles a whole job in order. Each frame applies its field replacements first. With k equal to zero it returns every final value. A positive k requests position indices by decreasing final score, breaking ties by earlier position. All state is local to the call.

## Two ways to reduce ranking work

**Few intermediate values.** New keys can still share the same output from `score`. When a sample suggests repetition, a ranking batch of up to 4,096 items checks its actual set of intermediate integers. With at most 64 distinct integers, each maps to a list for its final score. Different integers that tie share the same list. Visiting positions from left to right preserves their order within each list. Collection can stop when the highest list holds k entries. Otherwise the algorithm visits lists in decreasing score order. For a single winning intermediate value, successive tuple searches can find the first k matches directly. A failed search falls back to the lists.

For example, consider 256 new keys from 0 through 255, scored modulo four and then divided by two with integer division. The first frame evaluates all 256 keys, discovers the four intermediate values and calls the second stage four times. Values 2 and 3 share the winning list. For k equal to five the answer is (2, 3, 6, 7, 10). Only the position collection stops after index 10. Discovery reads the whole batch.

**Many values.** For small k, a stable sort of a prefix establishes a cutoff. Its length is a power of two near `sqrt(n * k)`. This route requires `4 * k < n`, so the prefix contains at least k positions. Keep the best k of that prefix. Every other prefix position already loses to those k. A later position equal to the cutoff also loses because it came later. Only strictly higher suffix scores join the candidates. A second stable sort preserves tie order both within and across the two parts. A single winner uses the first maximum. Small batches and large k can use a full stable sort.

## Setup and limits

A sample of up to 64 positions or matching ends of adjacent batches can trigger caching. These clues only choose a method. Source hits require exact keys and unchanged fields. Any effective field edit drops the source table, even an irrelevant edit. This handles changing branches without tracking individual reads. Equal intermediate values still have equal final values because the second stage is pure. Replaying an earlier tuple requires exact agreement at the corresponding stage.

The two optional tables each clear on overflow at 4,096 entries. Temporary storage is linear in the batch size beyond the tables, field state and returned answers. With ordinary hash costs, grouping n positions into d final scores costs O(n + d log d) excluding callback work. The cutoff route scans the batch and sorts a prefix and the surviving candidates. Increasing scores can admit almost the entire suffix, giving O(n log n) work. Misleading samples, hash collisions and cheap callbacks can make direct evaluation preferable.

Run `python3 -B -bb check.py` to compare both callback forms with direct evaluation and full sorting, including large integers, conditional reads, ties, empty frames and cache overflow.
