# Streaming distinct keys and numbering repeats

Short batches use nested maps. Larger batches sample both ends for repeated inputs. Two or more repetitions trigger a dictionary of distinct records. Its insertion order links each answer to the right record, and a lookup restores the original order.

The second decision uses up to 256 actual prepared values. If they look distinct, the prefix and remaining iterator stream into the final map. No second output array or full intermediate list is needed on the distinct path.

When prepared values recur, each distinct key gets an integer in arrival order. Finishing once per key and selecting by those integers preserves duplicates without retaining every copy of a large key. A uniform prefix can be represented by one key and a count.

Sampling can miss savings. With 4096 distinct inputs, if the first 64 prepared keys differ and the remaining 4032 share one key, the algorithm still calls finish 4096 times.
