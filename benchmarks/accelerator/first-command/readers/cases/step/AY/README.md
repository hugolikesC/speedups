# Reading signed layout adjustments

A layout file can combine positive scale factors with negative offsets. The `tiny` file describes one coordinate and one step. The `zeros` file mixes spaces, tabs and line breaks. Its negative zeros must decode as ordinary zero in the state, a matrix and the tick count. The `grid` case alternates signs at maximum dimension, schedule length and tick count. The `padded` case inserts whitespace before a negative offset to reach exactly 128 KiB.

The `leading` case spells a coefficient as `-01`, which violates JSON syntax. In `below` the initial coordinate falls one unit below the minimum. In `above` only the last grid offset exceeds the maximum. The `negative` document has a negative tick count with 5,001 digits.

Checks decode JSON, assemble long integers in chunks and verify shapes and bounds without executing schedules.
