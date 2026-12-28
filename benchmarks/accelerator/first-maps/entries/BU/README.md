# Garden tool board occupancy

A garden shed has two rows of 16 hooks. Each hook holds one hand tool.
The board reports a 32-bit integer with a set bit for each occupied hook.
The inventory display needs the number of tools present at each reading.
For example, the mask `0x80000009` marks hooks 0, 3 and 31, so the count
is three. An empty board gives zero and a full board gives 32.

## Snapshots

The generator starts from an alternating pattern and changes it using the
seed. It combines this fixed starting mask with consecutive binary reflected
Gray codes by exclusive OR. Each step changes one hook, as for a pickup
or a return. The Gray code is reversible by recovering the bits from most
to least significant. Applying the same starting mask twice cancels it,
so distinct step numbers always give distinct snapshots. At most 8192
steps vary the low 13 hooks. The other hooks stay fixed during a sequence.

## Batch counting

A single reading needs one integer population count. The batch path passes
the built-in integer method directly to `map` and collects the results
in a tuple. This removes a Python wrapper call per reading. Every reading
is handled independently, so reordered, repeated or unrelated snapshots
produce counts in the supplied order. The method also accepts an empty
batch. It needs no lookup table or state from previous calls.

For these fixed-width masks the work is linear in the number of readings.
Apart from the result, the iterator needs constant space. Small batches
still pay for creating the iterator. Long runs of equal masks could favor
a method that counts once and repeats the answer. An ordinary caller
already mapping the built-in method performs the same work.
