# Gather answers from sampled keys

Short batches use nested maps. Larger batches sample raw keys across the tuple. The second stage checks a prefix of actual prepared values and keeps those values in the stream. With distinct keys, only the samples need indexing.

A sample with many repeats may already contain every key. The method computes its answers and tries one dictionary lookup per position using `itemgetter`. A miss triggers one repair pass over the keys. Removing previously evaluated keys from the pending set avoids repeating those calls. Moderate repetition goes straight to a full index. The tables use exact keys and never inspect final answers. Auxiliary space is at most linear.

A costly case is a long alternation between two prepared keys with a third key appearing only at the end. Almost the entire gather succeeds before the method must index the batch and gather again.
