# Advancing a periodic schedule of integer updates

For fewer than two periods, the engine runs at most 31 steps directly.
Otherwise it composes the steps in order. Each product uses separate input
and output buffers, preserving simultaneous assignments. Binary squaring
produces powers of one complete period. Applying the selected powers
accounts for every whole period. The remaining steps start at the first
schedule entry.

Each power can reveal independent translations, resets or reflections.
For example, squaring a swap with offsets gives two translations.
When the power and state still fit in machine integers, translations
accumulate directly, resets overwrite and reflections depend only on parity.

For a machine product, the largest offset plus the dimension times the
largest possible term bounds every partial sum. If this bound cannot ensure
safety, the engine recomputes that product with arbitrary precision.
It checks completed entries against 4096 bits, allowing cancellation within
a dot product. Summing up to 17 terms needs at most 8197 temporary bits.

General composition costs cubic work in the dimension per matrix product.
The number of squares grows logarithmically with whole periods.
