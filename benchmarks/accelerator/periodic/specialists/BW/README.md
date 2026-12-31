# Counting replay and archival reads by phase

The first five fields are sealed capture sizes in blocks, newest first. Two counters record replay and archival reads. Before inserting a capture, replay reads the newest two at one rate and the older three at another. Archival copying reads the oldest once. For fewer than five ticks, explicit windows in the original coordinates give both counters and all surviving slots.

For longer runs, imagine the recipe had always been running. Each phase then sees the five preceding scheduled loads. Divide the horizon into complete periods and a remainder. Every phase in the remainder receives one extra visit. Weighting each window by its visit count gives the totals for this imagined history.

Subtract the imagined starting sizes from the actual ones. The newest difference contributes to two recent reads and three older reads. Each successive difference leaves one tick sooner. Every difference contributes once to the archive. After five ticks the imagined and actual slots agree exactly, even for signed inputs.

Time and temporary storage are linear in the period, independent of the number of repetitions apart from integer size.
