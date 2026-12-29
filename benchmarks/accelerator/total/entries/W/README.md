# Gather answers from a small vocabulary

Repeated records can share both computations. Distinct records can also
prepare to the same value and share the final computation.

At each stage the mapper samples up to 80 positions. It checks constant
runs exactly and uses the sampled repeat rate to choose between direct
mapping and grouping. When a few distinct keys seem to cover the batch,
it evaluates them and tries to gather every answer in input order with
`itemgetter`. A missing key triggers one pass to identify all unseen keys.
Only those need evaluation before the final gather.

This can avoid building a full index. Two common keys and an unsampled
third key near the end can force almost two complete gathers. Cheap,
distinct jobs also pay for sampling and storing the prepared tuple.
