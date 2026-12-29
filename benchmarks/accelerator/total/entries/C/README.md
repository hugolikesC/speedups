# Sample before grouping

Each stage needs a pure total callback and one exact key type, either int, str or bytes. Small batches use nested maps directly. Larger batches check both ends for repeated inputs. A prefix of actual prepared results tests second-stage reuse. Samples grow roughly with the square root of batch size. With little repetition, the prefix feeds back into the stream without building a full table.

For a small apparent vocabulary, the code computes sampled answers and tries dictionary lookups across the sequence. A miss triggers grouping of only the remaining keys. Other repetitive batches group all distinct keys directly.

Repeated keys can save expensive conversions. A unique prefix can hide a constant prepared suffix. Repeated edges around a mostly unique middle can trigger unnecessary tables and a second lookup pass. Storage is local and at most linear.
