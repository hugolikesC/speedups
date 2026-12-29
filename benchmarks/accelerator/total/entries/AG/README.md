# Sharing a constant tail across two stages

The mapper processes blocks of 4,096 positions. It checks for reuse before preparation and again on the prepared values. A list of distinct measurements can end in a long run of the same display category.

When the last few keys suggest a run, its maximum possible length is the last key's total frequency. The mapper searches that far back, finds the first match and verifies that every remaining key agrees. It can then repeat one answer across the suffix. This evaluation order requires pure, total callbacks.

The mapper samples spaced pairs. It groups keys if the sample contains duplicates or at least a quarter of it is already cached. Otherwise it evaluates directly. Exact equality determines reuse. Separate tables last one call. Storage is linear.

A single sampled duplicate among otherwise distinct keys can trigger thousands of dictionary entries to save one cheap calculation.
