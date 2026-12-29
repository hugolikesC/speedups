# Verify a small key set while expanding answers

At each stage, sample neighbors and spaced positions. If the sample is distinct, map directly. Moderate repetition prompts an exact count of distinct keys. Uniform batches need one answer.

When a few keys dominate the sample, compute just their answers. For larger batches, operator.itemgetter requests the whole sequence of keys from that dictionary. A successful lookup verifies coverage and returns the ordered tuple in one operation. On a miss, collect every key, remove the ones already evaluated, fill the gaps and retry. Preparation and finishing must be pure and total because this changes evaluation order.

Distinct records can still share prepared values. A rare unsampled key near the end can waste almost a full expansion before the retry. Cheap callbacks on unique records can also lose to the cost of sampling and storing prepared values.
