# Find the waveform tile for an edit marker

An editor stores a preview in tiles of 256 columns. Each column summarizes 256 sample frames, so one tile covers 65,536 consecutive frames. Each marker is a nonnegative frame offset from the start of the project, shared across audio channels. Tile numbers start at zero. A marker at frame 65,535 belongs to tile zero and one at frame 65,536 belongs to tile one. The result gives one tile number per marker in input order, including duplicates. Only metadata is needed.

The generated markers form a regular navigation grid in a 48,000-frame-per-second project. The seed sets the first offset and a positive spacing of 12,000 to 47,999 frames. The resulting offsets are distinct. Even with the largest allowed seed and 8,192 markers, the final offset is below 1,467,000,000 frames.

The scalar calculation divides by 65,536 and rounds down. Since 65,536 is two to the sixteenth power, discarding the lowest sixteen bits gives the same tile number. The batch version maps the built-in right shift over the offsets with a constant shift count. It does not depend on grid spacing or marker order.

The batch still shifts every offset. A very short list may not justify constructing the iterators, and many copies of the same marker still require repeated shifts. The shift count depends on this preview format. A different tile width may require ordinary division.
