# Sort keys for a video cue list

A video editor groups imported cues by the frame in which they appear.
Each unsigned record holds the cue time in whole milliseconds above a
16-bit cue ID. Several layers can have separate cues at the same time.
The result contains one zero-based frame number per input position.
A stable sort on these keys keeps the import order within each frame.

The timeline runs at 25 frames per second from time zero. Each frame
lasts 40 milliseconds. For example, record 65,536,042 has cue ID 42 and
time 1,000 milliseconds, so its key is 25. Even the largest ID at 39
milliseconds still belongs to frame 0.

The synthetic import starts at a seeded offset and assigns cues to the
first k sample times of a 60 Hz source in rotation. Rounding those times
down to milliseconds leaves successive samples at least 16 milliseconds
apart. The cue ID is the import position, so all records are distinct.
The largest batch fits in 16 ID bits, and the packed records stay below
2 to the power of 47.

Extracting the timestamp first lets a caller reuse a frame conversion
across cues from many layers. Here the conversion is a single division.
The batch implementation combines the two stages using 65,536 packed
units per millisecond. For a cue in frame f, the remainder after removing
f whole frames is at most 39 times 65,536 plus 65,535. That is one less
than the packed frame width of 2,621,440, so a single integer division
gives the exact key regardless of the ID.

The batch uses a built-in division operator and a repeated divisor. Its
iterators use constant space and process each occurrence independently.
Iterator setup can dominate tiny batches. A format with a different time
origin or fractional frame duration needs a new conversion.
