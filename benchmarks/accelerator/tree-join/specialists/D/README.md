# Home temperature audit specialist

The solver accepts the fixed five-table audit schema. Group certificates by meter and bench tests by lot, retaining both count and weight sum. Apply the meter summaries to reference readings and accumulate by trial. Apply the lot summaries to profiles and accumulate by probe. Consecutive lookups reuse a result only after checking the key.

A reading fixes both trial and probe. Their choices are independent for that reading, so counts multiply. Distributing the product of their weight sums includes every pair. Adjacent readings with identical home, trial and probe can therefore share two lookups. Their multiplicity contributes to the count and their signed sum to the score. Missing matches contribute nothing. Zero scores retain their counts.

The dictionaries accept arbitrary signed keys. Shuffling can remove opportunities for reuse. Distinct keys require storage, and final home labels require sorting.
