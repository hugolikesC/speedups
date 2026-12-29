# Expanding runs of prepared keys

Pure, total callbacks allow sampling both ends before the middle. The mapper checks for repeated inputs and keeps the prepared samples for use in the result.

When each prepared end is constant, `groupby` runs preparation on the middle and compares each key with the current run. A local dictionary shares finished answers across runs. A verified constant batch needs just one answer repeated throughout.

Scattered repeats at either stage use a table built from the observed keys. A new midpoint key triggers full key collection. On a later miss, only unseen keys need conversion before another lookup pass restores order. Distinct samples favor direct mapping.

Work is expected linear for ordinary hashing, with linear auxiliary space. Constant ends surrounding an alternating middle are misleading. Grouping then creates almost one Python loop iteration per position, which can outweigh skipping a cheap finish.
