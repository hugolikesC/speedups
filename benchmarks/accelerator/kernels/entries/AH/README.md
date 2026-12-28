# Switching between direct evaluation and memoization

The processor learns from completed lookups. It needs no cost model for the callbacks. The key idea is to keep a few **valid results** from an otherwise direct frame. A recurring key then supplies evidence of reuse only if its actual inputs still hold.

## Choosing a path

A first nonempty batch that fits in capacity warms the source table. A memoized pass maps the table lookup over the ordered items. Misses insert final answers and eviction waits until the pass ends. The increase in table length therefore counts misses exactly, including the first occurrence of each new key. Subtracting it from the batch length counts hits without a Python counter on each lookup.

A pass with at least one quarter hits and no overflow selects memoization again. Losing more than half the entries to field changes cancels this preference. Otherwise a cold decision examines at most 24 evenly spaced positions. Repeated keys plus distinct live table hits estimate how many sampled calls can be skipped. One eighth suffices. In a batch at least as large as the square of the sample size, even one sample duplicate suffices. These thresholds are heuristics.

A direct pass drops the previous source table. If capacity covers at least one eighth of the frame, a prefix of length `min(8, ceil(n / 32))` goes through the normal cache. The rest use direct iterator maps without read tracking. Both parts consume the same iterator in order. If sampling misses reuse next time, a surviving prefix key anywhere in the new frame can trigger memoization. This extra membership scan handles shuffling. A routing change can invalidate the entire prefix before the decision, while edits to unused fields leave it intact.

The post table has a separate decision. Each source miss performs one post lookup. When at least half the observed post lookups hit, even the direct tail uses the post table next time. This can reuse common scores from unrelated source keys. Overflow clears the post table after the pass.

## Correctness

Watched misses eligible for retention read through a temporary dictionary. A first read copies the current value. A repeated read uses the copy. Keys with the same set of observed fields share a list, indexed from each field. A changed value removes all affected lists and their source entries before any evaluation. No-op replacements leave them alone. A key that read nothing needs no index.

For a surviving entry, the first read must be the same by determinism. Each unchanged answer preserves the next choice, including conditional routing, through the return. A recomputed key records its new path. Post results depend only on the raw integer. Skipping either cache therefore changes work only.

A complete frame is retained only if it and all its keys fit. Any source invalidation cancels replay. Otherwise equal ordered inputs have the same reply. Ranking uses the first maximum for one winner or a stable descending sort of positions by final value. Equal scores keep their original order, including repeated keys.

## Costs and limits

With ordinary dictionary costs, mapping and sampling take at most linear work in the frame length plus callbacks, field reads and dependency indexing. Each update costs one field check plus the affected group memberships and invalidated keys. A large group can make one update expensive. Ranking takes linear work for one winner and up to O(n log n) for more. Integer operations and callback costs depend on the inputs.

For capacity C and F fields, resident space includes O(F + C) entries and up to O(C F) field memberships. The reverse index shares memberships for equal read sets. Dropping a table can cost work proportional to its entries and memberships even on a short frame. Temporary tables and output can add O(n) entries. Only the first C live keys have persistent dependencies. Later insertions are removed in reverse order or dropped by rebuilding the retained prefix. Zero capacity leaves no stored results between frames.

A repeated header can promote unrelated work, and striding can miss clustered duplicates. An old cohort can occupy capacity while newer keys spill. Cheap callbacks can cost less than sampling, tracking or hashing. No timing conclusion follows from the checks.

The transferable mechanism is a small dependency-tracked prefix on the direct path, paired with exact hit counts from table growth. A runtime can use both with its existing invalidation rules. It need not instrument every cold operation to detect a return to stable work.
