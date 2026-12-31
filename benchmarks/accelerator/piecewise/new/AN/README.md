# Counting distance calculations in a frame sequence

A motion review tool tracks two coordinates per landmark. After each
frame arrives, it reports the number of frame pairs whose squared
distance exceeds the mean for the current sequence. Reports begin once
enough frames have arrived. Each report runs independently.

The first pass finds the mean. If all pair distances fit in the scratch
buffer, the second pass reads them back. Otherwise it calculates them
again. An exact fit uses the buffer.

Each coordinate contributes a subtraction, a multiplication and an
addition into a running distance. With k landmarks this costs 6k scalar
operations per pair. At index x there are x(x+1)/2 unordered pairs.
Doubling the buffer capacity lets the fit test use integer coefficients.

The total counts only arithmetic inside distance calculations. It
excludes the mean reduction, comparison, tracking and storage costs.
Large inputs test exact arithmetic beyond practical sequence lengths.
