# Placing sound editing markers on a project timeline

An editor imports marker lists from several recordings. Each recording has
a sync point on the project timeline. A marker can fall before or after that
point. The task is to return the nearest signed project sample number for
each marker, with half samples going to the later position. Only synthetic
metadata is involved.

Each ASCII row contains four fields separated by single spaces. The first
is the sync time in hours, minutes, seconds and exactly three millisecond
digits. Next come the source and project sample rates in samples per second,
then the signed offset in source samples.

For example, `00:00:00.001 48000 44100 +7` places the sync point at 44.1
project samples. The offset adds 6.43125 samples, so the answer is 51.
Rounding each part separately would incorrectly give 50.

## Reusing a sync point

Let M be the timestamp in milliseconds, S the source rate, P the project
rate and x the signed offset. The single-row calculation combines the two
times and rounds once using integer floor division.

    ((M * S + 1000 * x) * P + 500 * S) // (1000 * S)

The batch calculation groups exact rows in insertion order. When there is
only one distinct row it converts that row once. Otherwise it separates
each final offset and looks up the preceding header. Each new header needs
one timestamp parse and one reduction of P/S to the fraction p/q. The
table stores p, q and a bias.

    bias = ((M * P + 500) * q) // 1000
    sample = (bias + p * x) // q

The discarded fraction of the bias is less than one. Once the integer
offset term has been added, that fraction cannot carry an integer remainder
of at most q minus one across the next multiple of q. This argument also
holds for negative offsets because floor division gives a nonnegative
remainder for positive q.

Unique rows already have the required order. If rows repeat, a final
lookup restores every occurrence. Both dictionaries are local to the call.
For bounded row lengths and ordinary hash costs, work is linear in the
number of rows. Extra storage scales with the distinct rows and headers.
The cost of indexing can outweigh the savings for short lists or lists
with a different header on every row.

## Synthetic inputs and checks

The generator interleaves takes with distinct timestamps. Within one take
each cue occupies a different half-second interval, starting one second
before sync. These intervals make the rows distinct even for 8192 cues.
Timestamps stay below 24 hours, offsets below 511 seconds in magnitude
and rates at or below 96000. The resulting sample magnitudes are below
2 to the power of 33. Positions are never clipped at zero or midnight.

Run `python3 -B -bb check.py` for hand-worked answers, exact rational
arithmetic checks, all rate pairs, two full-size inputs, permutations,
repeated markers, mixed headers and empty batches.
