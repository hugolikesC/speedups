# Direct evaluation with selective duplicate suppression

Each job starts without a lookup table. A frame identical to the preceding one can reuse its reply if no field changed. Otherwise a tuple count tests for a uniform frame. A uniform ranking needs only the first k positions. A uniform full reply needs at most one evaluation.

For 8 to 4096 items, the first count also serves as a probe for duplicates. If the first item is unique, the middle item gets one probe. A repeat at either position warrants building a dictionary of the current keys in order of first appearance. The dictionary earns its place if it saves at least one quarter of the evaluations even without prior hits. These cutoffs limit setup and table size. They are heuristics.

On admission, each distinct key gets its final value from the previous table or from one call to each stage. A gather by key restores the original order and all duplicates. Later frames can use this table directly for permutations or subsets. A missing key causes a fresh decision. Other frames use nested maps for plain scores or a comprehension for watched scores. No job retains work from another job.

## Exactness

The field dictionary is private. Every effective update discards both shortcuts before considering the current frame, including updates on empty frames. Until then a repeated key has identical inputs even when the score makes conditional reads. No reader or dependency trace is stored.

On a fresh table the first key attaining the maximum has the earliest winning position. This shortcut applies only to a single winner and the current insertion order. For a reused table, selection uses the current positions. When many copies are likely, counting the highest grade can prove it fills the whole ranking. Successive searches then start after the last hit, so ties across different keys stay interleaved. Otherwise stable descending sorting preserves position order for equal grades.

## Costs and limits

For n items, probing and gathering take linear work under ordinary hashing. An admitted frame with u distinct keys needs at most u pairs of callback calls. Ranking takes linear work for one winner or the tied maximum shortcut and O(n log n) in the sorting case. Beyond the returned replies, space covers the fields, a constant number of tables of at most 4096 keys each and O(n) temporary storage. Large integers and hash collisions can increase costs.

Two unique probes can miss a repeated group. A rare repeat can trigger a discarded table. A late miss can waste most of a gather. Cheap callbacks may cost less than this bookkeeping, and even an unrelated field change loses all reuse. The checks exercise both the shortcuts and these fallback cases against fresh evaluation and full ordering.
