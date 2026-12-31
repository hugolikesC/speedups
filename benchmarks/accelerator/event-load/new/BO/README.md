# Gain automation on a cinema ambience bus

A mixer checks how long the background sound passes through each combined gain setting. All controls act in series on the same signal, so their adjustments add in tenths of a decibel. Zero means unchanged gain and can occur when opposing adjustments cancel.

Each scene has a base trim. Short boosts bring selected details forward. A reduction starts six frames before dialogue and usually continues nine frames after it. A second reduction covers the spoken line itself. Close exchanges can overlap, and the last scene may contain only a partial set of edits.

The source uses 24 frames per second. Each boundary rounds to the nearest reporting tick with ties rounded up. A coarse grid can collapse brief edits. The output counts ticks per setting. This model represents stepped automation and omits smoothing, signal levels and the listener's perceived loudness.
