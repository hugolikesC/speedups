# Keeping recurring results through a short sweep

A batch can touch hundreds of one-off keys between uses of a small working set. Charge one credit per batch that needs more slots than are available. An idle cache or a long scan within one batch then has little influence on how long a result survives.

Each stage has its own credit bands. The first stores final values by source key. The second stores post results by raw score and sees one request per distinct source miss. Grouping the current requests before eviction protects every resident hit, even a hit at the end of a scan. Hits get 15 credits. New keys get one, or three for repeated demand. During competition a byte table adds four credits if the same hash slot recorded a miss or eviction in the previous eight contests. Collisions affect admission only. Exact dictionaries serve all results.

On overflow, rotate the bands down one place, merging expired keys at zero. Promote hits and consider newcomers from highest to lowest credit, in first occurrence order within each band. Newcomers win ties with idle residents. A promoted entry survives seven subsequent contests unless invalidated. It still has at least eight credits then, above every newcomer. The eighth contest can evict it. There is no bound on time to first admission.

## Correctness and integration

Apply replacements first. Remove all cached sources that read a changed field and clear the saved frame on such an invalidation. An unaffected execution sees the same replies up to every branch, so its original read set remains sufficient. Rebuild both directions of the dependency index on recomputation. Eviction also removes those edges. Post results depend only on their exact integer input.

**Reserve source slots before scoring.** A runtime can then skip collecting dependencies for transient misses. They still share their results within this frame. Capacity zero retains only field state. A saved frame requires every source to remain resident and its length to fit. Gathering final values restores duplicates and order. Ranking uses first maximum, stable heap selection or stable descending sort over increasing positions.

## Costs and limits

For n positions, ordinary dictionary operations give expected amortized linear batch work plus callback costs, changed fields, edges installed or removed, and one bounded byte table scan per contested stage. The tables have 512 to 32768 slots each. Each admission can expire into the zero band once before reuse or removal. Large sweeps rebuild value dictionaries. Ranking adds O(n log k) for small k above one or O(n log n) for a full sort. Large integers and hash collisions can increase costs.

Scratch space is O(n) besides dependencies. With capacity C and F fields, retained storage is O(C + F + 1) plus up to C times F read edges and bounded hint tables. Frequent invalidation, cheap callbacks and rapid changes of working set can waste maintenance or delay admission.

The four-slot hand check models 262 source misses across 268 positions versus 265 for serial least recently used eviction. Three keys survive seven batches of 37 unique intervening keys each. These counts describe that input only.
