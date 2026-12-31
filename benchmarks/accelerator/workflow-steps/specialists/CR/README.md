# Summing display costs across title skips and rewinds

Each animation occupies consecutive frame numbers. Playback advances by one except for a possible jump over an alternate title and a rewind at the last frame. A short final clip has only the rewind. A poster repeats its own frame.

The solver scans both directions from a requested frame to find its clip boundaries. It records cumulative costs before each frame. If playback crosses the title jump, the solver advances the endpoint by the skipped width and subtracts the omitted cost. The animation repeats entirely after the jump. Dividing the adjusted distance from the loop start by its length gives the lap count and final offset. Each lap adds the same signed total.

Short previews can run directly. Longer previews share one index per visited clip. A second indexed clip triggers an archive-wide lookup table. Time and space are linear in frames plus requests. Additional jumps within a clip would invalidate the calculation.
