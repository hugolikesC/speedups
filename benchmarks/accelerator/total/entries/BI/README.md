# One lookup per position for recurring keys

Look for repetition among the inputs and again among prepared values, even when every input differs. Matching pairs near both ends and the middle suggest runs. Sampling every eighth position, for example, covers every run of at least eight equal keys. Otherwise the stride changes halfway to reduce alignment with cycles. Distinct samples favor direct mapping.

For a compact sample, compute answers for its distinct keys and look up every position. A miss triggers one repair. Collect all keys, remove those already evaluated, compute the remainder and retry. Coverage depends only on keys, so false or empty results work unchanged.

One unseen key near the end of an otherwise regular batch can waste almost a full lookup pass. Cheap callbacks may cost less than grouping. Expected table work and auxiliary space are linear.
