# Tracking wasted rendering during a two-take preview

An editor loops over three to five frames from each of two takes. The renderer prepares two frames beyond the current one because it receives seek requests only at a cut. The monitor opens partway through the second pass.

All six fields measure GPU microseconds. The first three record the cost of frames in display order. The next two accumulate displayed work for each take. The last records discarded work.

Each tick credits the current frame to its take. Normally the queue advances and receives one new frame. At a cut, both remaining costs move to the discard total and the next take supplies three frames.

Every existing cost moves to exactly one destination. Each tick adds at most three bounded costs, so totals grow at most linearly. The model assumes repeatable rendering costs and immediate refills. It does not predict playback stalls or wall time.
