# Stop propagation at the final value and the ranking cutoff

Each stream owns its fields and two bounded dictionaries. One maps input keys directly to final integers. The other maps intermediate scores to postprocessing results. There is no per-key record holding an intermediate score or a list of field reads.

## Dependencies and equality

A read adds the current key to a set for that field. Changing the field consumes this set and marks those keys dirty. Equal replacements leave the set in place. Dirty keys can stay dormant until requested. A field read on an abandoned branch may still have a listener until its next change. That costs an extra evaluation at worst. Every current read is covered because a changed field marks its listeners dirty before the set is discarded. With all previous reads unchanged, determinism gives the same control flow and result.

The stream evaluates each missing or dirty active key once. It records new reads even when the final integer stays equal. For example, the hand check switches a calculation from a field containing 1 to a field containing 7. Both produce band 0. The next edit to the second field makes it 8 and creates a tie in band 1. Reusing the old dependencies after the switch would miss that tie. The kernel learns no threshold from examples and assumes no monotonicity.

## Ordered replies

For an identical retained input tuple, the stream intersects dirty keys with the previous active set. If all recomputed final values compare equal, it returns the saved answer without gathering positions. For ranking, one extra integer gives a stronger test. A changed key whose old and new final values are both strictly below the previous last winner cannot affect any winner, even across multiple such changes or repeated positions. A change touching the boundary triggers a fresh gather because position breaks ties.

The retained ranked vector is a witness for the saved answer. After a below-cutoff edit it may differ from current values at losing positions. The per-key dictionary still receives every changed value. If a fresh gather equals the witness, its ranking must be the same. This also covers changes in key order that disappear after postprocessing. A full reply can likewise reuse a previous equal tuple.

For a single winner the first maximum suffices. For short rankings a frequent maximum can fill every place by forward searches. Otherwise stable descending sorting preserves increasing positions within ties.

## Cost and limits

With capacity C and F fields, persistent storage is O(F + C + E) references for E listener memberships, at most F times C. The ordered input, active set, answer and ranked witness are retained only for frames of length at most C. On source overflow the stream keeps current keys, favoring those already cached, and intersects listeners with them. It skips recording reads for excess keys. Post cache overflow retains the newest insertions up to half the budget rounded up. Zero capacity uses only the field state between frames.

With ordinary hash costs, updates visit the replacement fields and their affected listeners. Repeated order can cost a linear tuple comparison plus an intersection over the smaller set and the callbacks for affected active keys. A new order takes linear space and expected linear work in frame length before callbacks and ranking. Compaction can additionally visit the cached keys and listener memberships. Ranking takes linear work for the maximum cases or O(n log n) for n positions by sorting. Large integers can increase comparison and hashing costs.

Broad edits, changing branches, sparse reuse near capacity and cheap callbacks can leave more bookkeeping than useful savings. The transferable rule is to renew dependencies before testing equality, then let the final consumer decide whether a changed value is observable. A ranked consumer can maintain the strict cutoff test without a position list per key.
