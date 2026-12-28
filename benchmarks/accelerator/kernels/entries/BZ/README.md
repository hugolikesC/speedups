# Adaptive reuse across short scans

The source cache maps keys to final answers. A second independent cache maps intermediate integers to final answers. Distinct source keys can share a post calculation. Each stage makes its own decision on the work that reaches it.

## Choosing a path

Sample up to 32 positions, using staggered offsets in the two halves of longer batches. Estimate saved calls as sample length minus distinct sampled keys plus distinct sampled cache hits. The default threshold is one sixth of the sample. It drops to one twelfth when recent savings reach 12 out of 64 and to one twenty-fourth on evidence of protected reuse. The running estimate uses units of 1/64, weighting the previous estimate by three quarters and the actual saved fraction by one quarter with rounding down. Direct evaluation counts as zero savings. With zero capacity there is no persistent history.

If all sampled keys hit, try a full lookup. Any miss abandons that shortcut. Otherwise a promising sample triggers an exact distinct-key index. The same threshold must hold for the actual number of calls avoided before evaluating only missing keys. Every eighth nonempty stage with history enabled, starting at the first, a weak sample on a long input gets a second chance through a full distinct count. Direct evaluation uses bulk mapping. Both paths can admit results.

Each cache protects up to three quarters of its capacity. A sampled cache hit refreshes or promotes its entry. Repeated sample keys get priority on admission after successful deduplication. New scan entries evict the oldest unprotected entry. Larger direct scans admit at most eight positions from a rotating contiguous window. Small direct batches that fit the unprotected space can enter in full.

## Exactness and transfer

Apply real field changes first. Each retained watched answer records its distinct reads, with a reverse index for invalidation. If every recorded value remains unchanged, the same first read returns the same value and inductively every subsequent branch and read agrees. Eviction removes both directions of the trace. The post cache depends only on its integer argument.

A runtime can choose admission before calling a watched function. Only the selected window needs a recording reader. The surrounding regions use ordinary dictionary lookup. This saves trace construction even when almost every score must run. A gather restores input order after deduplication. Ranking processes positions in ascending order with stable descending selection, including ties between duplicates.

## Costs and limits

For n input positions, expected work under ordinary hashing is linear in n plus callback work, replacements, reverse links visited and trace links inserted or removed. Integer costs depend on bit length. Ranking adds a linear scan for one winner, O(n log k) worst case for a small heap or O(n log n) for a stable sort. With F fields and capacity C, retained space is O(F + C + D), where D is at most C times F distinct read links. Temporary storage is O(n + C) plus the new admission traces. No ordered frame is retained.

Sampling can miss scattered reuse or overestimate it on periodic inputs. A failed lookup or an exact count can add a pass. Cold keys can displace a useful entry before its second observation, and old protected entries can crowd out a new working set. Cheap callbacks and frequent broad changes can make tracking cost more than recomputation.

The checks include a four-key burst followed by nine disjoint 37-key scans at capacity 16. They verify retention, compare every output with direct evaluation and exercise a miss hidden between sampled positions. A separate check uses identical ten-position inputs after different histories to verify that feedback changes the decision.
