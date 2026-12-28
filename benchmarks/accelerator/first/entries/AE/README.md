# Share postprocessing across items and field changes

A score can have many more inputs than distinct outputs. For example, many items can land in the same display band, even if a setting changes which band each item occupies. The final calculation sees only the band. A cache keyed by that integer can survive every field change within one job. It calls the supplied postprocessor at most once for each distinct score encountered.

The implementation makes a second cache for complete item results if at least a quarter of the first 32 items of a nonuniform frame repeat earlier items in that sample. Shorter frames use the same fraction of their available items. This sample needs no callback calls. The cache stays enabled for the job. A real field change clears its entries and invalidates the last input tuple. This conservative rule covers conditional reads, repeated reads and changes submitted with an empty frame. The postprocessing cache remains valid because the final function is pure and has no other inputs.

An exact repeat of the preceding item tuple with unchanged fields reuses its reply. A frame of identical items needs a single evaluation for a full reply. For ranking, those positions all tie, so their order is already known. Other frames can reuse a ranking when their complete final value tuples compare equal.

For a small request covering at most one eighth of the positions, the algorithm looks for enough occurrences of the maximum to fill the request. Each search starts after the previous match. The earliest matching indices win every tie. If there are too few maxima, or the request is larger, a stable descending sort preserves position order within ties. A single winner always uses the first maximum.

## Costs and limits

The first job pays for all cache creation and filling. With ordinary integer hashing the expected work outside callbacks is linear in the number of fields, replacements and positions, plus up to O(n log n) for each sorted frame of n positions. The limited search for tied winners can add a linear pass before a sort. Hash collisions and very large integers can increase comparison and lookup costs.

Beyond the replies, storage includes the field dictionary, a frame of values and sorting space, one entry per distinct raw score, and up to one entry per distinct cached item since the last real field change. All caches are local to the call. A repetitive prefix can enable item caching just before a long run of unique items. Changes to unrelated fields can clear useful entries. Cheap callbacks with mostly unique scores can make the cache overhead dominate.

## Checks

The checker recomputes every position independently and fully sorts ranked answers. It includes conditional field reads, empty frames, ties, large signed integers and 120 seeded jobs. A separate five-frame example rotates 128 positions through four raw scores while changing a field. Each of the full-output and top-three runs makes four postprocessor calls for 640 positions. That count measures callback reuse only.
