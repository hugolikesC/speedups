# Reusing small vocabularies in a two-stage map

The mapper assumes pure, total callbacks and one exact key type per stage.
Each stage can use integers, strings or bytes.

Small nonconstant batches use direct mapping. For larger batches, spaced
pairs sample repetition before and after preparation. When a few
keys dominate, a table of answers for the sample may cover the entire
batch. If a lookup fails, the mapper retains those answers and fills the
missing keys in a second pass. Constant input needs one call per stage.
Moderate repetition after preparation activates a local `functools.cache`
around the final operation. Little evidence of sharing favors direct calls.

This suits many distinct records mapping to a handful of categories.
If every sampled pair repeats while other keys are distinct, the failed
lookup and extra tables can cost more than direct mapping. Intermediate
storage is linear in batch size.
