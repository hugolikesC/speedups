# Dense ranks for repeated labels

Distinct shelf tickets can share an aisle label. The mapper checks both tickets and prepared labels for repeats, sampling each end and positions across the middle. Short batches or sparse evidence favor direct mapping.

For a small apparent vocabulary, the mapper computes the sampled answers and tries one dictionary lookup per position. A missing key triggers a second pass that keeps those answers.

For that recovery and for moderate repetition, each dictionary insertion proposes the current table length as a rank. One setdefault call per position assigns consecutive ranks to new keys and returns existing ranks on hits. Insertion order then aligns answers with ranks. Only new keys need evaluation. The final gather preserves order.

Sampling can mislead. With 32 copies of one label at each end and 4032 distinct other labels between, the mapper builds 4033 ranks to save just 63 calls. Prepared labels also take linear space.
