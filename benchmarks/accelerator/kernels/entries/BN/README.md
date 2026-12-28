# Propagating changed scores through a bounded map and ranking

A cache hit returns the final integer directly. On a miss, the processor runs the source function and looks up its result in a second table shared across source keys. Both tables grow during the frame, so repeated keys and repeated intermediate values each need at most one evaluation per frame. With zero capacity both tables are cleared after the reply.

## When an edit can stop

The processor copies the fields and records a set of resident readers per field. It unions readers of actual changes, removes their old subscriptions in bulk, and recomputes only requested dirty keys. An unaffected deterministic call must follow the same path because every read on that path still returns the same value. New subscriptions replace the old ones even when the composed integer is unchanged. A branch can switch from reading one field to another while rounding hides its effect.

One saved request can serve unchanged orders if all its keys remain valid. A changed map result requires a fresh tuple. For ranking, let the cutoff be the old kth score.

* Changes strictly below the cutoff on both sides leave the winners untouched.
* Changes strictly above it on both sides can only reorder existing winners. Sort their positions numerically first, then stably by decreasing new score. This restores the correct ordering even when duplicate keys form new ties.
* Any score change touching or crossing the cutoff triggers a fresh ranking.

If the first two rules cover every change, the cutoff and the positions tied there remain fixed. This shortcut transfers to any runtime with an unchanged order, the old winning indices and scores, and an exact list of score changes. For different requests, exact equality with a saved full score vector also permits reuse of its ranking.

## Scans and admission

For at least 64 items, try the first recurrence of the first key within half the frame. Verify the entire repetition including its tail by tuple equality. A successful check needs just one block of lookups. Mapping repeats the block result. Ranking visits score groups in descending order, then blocks and offsets in increasing order, stopping at k. A duplicate inside a period can hide a longer valid repetition. Failed checks use the full input.

Each table trims independently. Old entries precede new insertions, so only the old prefix needs checking for absences. Under pressure, replace residents missed twice in succession before dropping excess new entries from the end. An intervening use without overflow clears that table's absence history. Source hits bypass the second table. No per-key recency nodes or forward subscription lists are needed.

Consider an empty cache, positive capacity C, distinct keys per scan and fixed fields. For a repeated scan of C + 1 keys, C stay resident after the first frame. Each repeat needs one source evaluation. Two alternating disjoint scans of length C preserve the first scan through the other one. Two consecutive visits to the second scan can replace the first. Three rotating scans can defeat this policy.

## Costs and limits

With ordinary hash costs, n items, tested block length p (n on fallback), and g distinct block scores, verification costs O(n) and periodic ranking costs O(p + g log g + k) after verification and callbacks. Full ranking costs O(n log n), or O(n) for a single winner. Reordering known winners costs O(k log k). Even matching saved orders can require O(n) comparisons. Map expansion costs O(n).

For F fields and E resident reader edges, persistent storage is O(C + F + E), including at most one order of length C or less. Temporary storage adds O(C + n) and the new reader edges. Updating fields visits the edits and their changed reader sets. Bulk removal can scan O(F + E) data plus transient edges during trimming. Pressure can add O(C + n) table work even for a small request. Many independent fields, short random requests and cheap callbacks can make this overhead expensive. Integer costs depend on their size.

Run `python3 -B check.py` for hand cases, deterministic differential checks, admission boundaries and resident dependency checks.
