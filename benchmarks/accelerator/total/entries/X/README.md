# Finding late repetition in two-stage maps

Pairs of neighboring keys sampled across both halves guide reuse. When just one half shows internal repetition, the algorithm can subdivide that half and process the other directly. This can isolate a repetitive tail after a long unique prefix. The same decision applies to prepared keys, so distinct records can share answers.

A small apparent vocabulary gets another sample at a different stride to check for regular row patterns. If the vocabulary stays small, the algorithm computes answers for those keys and tries dictionary lookup in input order. A miss triggers a full inventory. Only unseen keys need evaluation. Less concentrated repeats get a full inventory first.

Sampling can miss every repeat. Consider two sweeps through 2,080 distinct keys, the second in reverse order. With identity preparation, the samples are disjoint at both stages. Both sweeps then pay for every callback plus sampling and temporary storage.
