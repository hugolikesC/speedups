# Bounded reuse before and after a transformation

Suppose part numbers 201 and 208 both map to row 2, which a second function formats as `Aisle 02`. The row lookup can reuse that label for 208. A later request for part 201 can reuse the earlier answer without extracting its row again.

The first table stores positions. The input tuple already holds the keys and the growing output list holds their answers, so a slot needs only one index. The second table stores the exact type, prepared key and finished answer together. Its most recent entry remains valid across an input hit, even when the two hits refer to different rows. Consecutive equal inputs and repeated prepared values can bypass hashing.

Both tables use direct mapping. Integer low bits select a slot. Text uses low hash bits and bytes use the complemented hash, which separates text and bytes with identical hashes. Every hit checks exact type and then equality. Only plain integers, text and bytes can occupy slots. A collision replaces an entry. Other types bypass the corresponding table, so an unhashable input can still produce a reusable row. Answers are never tested for truth or compared.

The loop resolves each answer before starting the next item. A position reserved during a miss becomes readable on the next iteration. If a callback fails, the call exits immediately. Callback StopIteration becomes RuntimeError and all other exceptions propagate.

Jobs of fewer than four items run directly. Each larger job starts with two fresh tables sized to the next power of two at or above the input length, capped at 4,096 slots apiece. The recent entries refer to keys already represented in those tables. Including the output list and final tuple, storage is linear in the number of items. Short runs of cheap operations, mostly distinct keys, long strings with similar prefixes and integers spaced by the table width can make the extra checks or frequent replacements outweigh any savings.
