# Skipping setup for short mappings

`run` handles up to two inputs directly. A constant batch needs one answer.
Other batches below 16 use nested maps. Each stage assumes homogeneous
exact integer, string or bytes keys and pure, total callbacks.

For larger batches a prefix suggests whether to build a dictionary. The
prepared prefix feeds the output, so sampling never repeats a callback.
A table must save at least a quarter of the keys to justify gathering its
answers in the original order. On 8,192 distinct integers reduced modulo
seven, `check.py` verifies 8,192 preparations and seven finishes.

Late repetition can defeat both probes. With `tuple(range(256)) * 4`
and two identity functions, each stage still makes 1,024 calls and pays
for sampling. Early clusters can also trigger an expensive table that
the full batch rejects. Tables can take linear space.

Run `python3 -B -S check.py`.
