# Jumping between playback markers

One tick sends the screen interval (a, b) to (b, a + 5). A second tick gives (a + 5, b + 5). For q complete pairs, add 5q to both boundaries. If one tick remains, use the old end as the new start and the old start plus five as the new end.

Each new interval starts at the preceding end. The widths therefore sum to the final end minus the original end. Multiplying this difference by 800 gives the exact change in the audio cue. The ideal marker advances 2,000 samples per tick. Positive durations replace the offset with the difference between these markers. Zero ticks preserve the supplied offset even if it disagrees.

This works for reversed intervals and arbitrary initial markers. It assumes the fixed boundary rule and sample rates. Dropped frames or changing playback speed require a different recurrence. The shortcut uses a constant number of integer operations and retains no plan. Integer storage grows logarithmically with duration for bounded starting values.
