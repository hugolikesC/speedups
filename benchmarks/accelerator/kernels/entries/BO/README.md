# Adaptive reuse and stable selection across a large tie

The source table maps each key to its final integer. On a miss it computes the score and calls a second table keyed by that raw score. On a direct source pass the kernel maps the score function across the frame and makes a separate reuse decision for the raw scores. This allows distinct input keys to share an expensive final calculation. A memoized source pass always sends misses through the second table to avoid staging a separate list of misses.

## Reuse decision

Take at most 32 evenly spaced entries. A memoized pass on that sample would save one call for each repeat and one more for each distinct entry already in the table. Choose memoization if this covers at least a third of the sample. Lower that threshold to a sixth after a measured hit rate of at least half. When the sample is weak but the entire frame fits the capacity, admit a cold frame to discover reuse across frames. After a measured rate below a third, bypass up to three such weak samples before trying again.

The transferable shortcut is to measure misses by subtracting table sizes. Each miss inserts exactly one key. The pass starts after invalidation and ends before eviction, so subtracting growth from lookup count gives exact hits without a Python counter on every lookup. Source misses are precisely the number of post lookups in that path. Direct passes need no measurements. At zero capacity each table is temporary and no history is learned.

## Exactness and bounds

The watched source records the fields read by each cached key and the reverse sets of readers. A changed field invalidates all its readers before lookup, including on an empty frame. Every surviving key gets the same answers to its previous reads, so determinism preserves every branch. Recalculation records a fresh set. No dependency tracking is needed at zero capacity. An identical ordered input can reuse the reply only while its source entries remain valid. Exact equality of final score vectors also permits reuse of a ranked reply after edits.

For a single winner the first maximum wins. For larger requests on at least 48 entries, two agreeing interior probes nominate a candidate. A full count must confirm at least seven eighths equal. Positions above the common score are stably sorted in descending order. Gaps between exceptions supply tied positions in ascending order. Lower exceptions need sorting only if the answer extends past that tier. The fallback is a stable descending sort of all positions.

For n entries and r exceptions the confirmed case costs O(n + r log(r+1) + k) including output. General sorting costs O(n log n). Mapping takes expected linear table work plus callbacks and recorded reads. Changes visit supplied fields, affected reader sets and the dependencies of evicted entries. Overflow can also cost a table scan. If the frame fits, source overflow keeps its keys. Otherwise it clears the table. Post overflow clears the post table independently.

With capacity C and F fields, persistent storage is O(1 + F + C(1 + F)) including reverse sets and ordered data. A pass can add O(n) references and one edge per distinct field per new watched key. These bounds count integer objects as units and assume ordinary hashing. Large integers and collisions can increase costs.

Sampling can alias a periodic stream. Admission, dependency sets and eviction can cost more than cheap callbacks, especially with frequent edits. A rare probe value can hide a large tie. Even a confirmed tie takes scans, and a nearly ordered input can already be cheap to sort. The thresholds are heuristics. The checks establish agreement on finite examples and make no timing claim.
