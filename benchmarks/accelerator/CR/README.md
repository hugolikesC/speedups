# Forecasting busy minutes at running event checkpoints

A timing dashboard highlights the twelve busiest checkpoint minutes in
the current view. Each item is a screen position's requested slot, encoded
as 128 times the checkpoint number plus the event minute. Checkpoints
run from 0 to 11 and minutes from 0 to 127. A comparison pane may repeat
a slot. Both positions compete for places on the display.

## Forecast and inputs

Eight start waves have release minutes and entry counts. Each checkpoint
has an estimated travel delay. The 28 fields are start_0 through start_7,
entries_0 through entries_7 and delay_00 through delay_11. Minutes and
delays are integers from 0 to 127 and each wave has 0 to 10,000 entries.
Apply a frame's replacements before answering its requests. Each view
has at least twelve positions.

The model puts 10%, 20%, 40%, 20% and 10% of a wave's scans into five
successive minutes, starting at release plus delay. The score adds all
waves in tenths of a scan. Only waves in that five-minute window need
an entry count lookup. Round the combined score half up to whole scans.
Rank by this rounded number, breaking ties by earlier screen position.
Return the twelve zero-based positions in that order.

For example, a wave of twelve entries contributes displayed counts
1, 2, 5, 2 and 1 when no other wave overlaps it. Two separate waves
each contributing three tenths in one minute yield one displayed scan
together. Rounding them separately would lose that scan.

## Changing views

The ordinary dashboard rotates through four saved panels of three
checkpoints over 56 minutes. Some rotations add a comparison pane.
Travel estimates are revised as the display runs, and small groups
occasionally move between adjacent waves. The adverse planning view
tries different start lists and travel estimates while moving a shorter
window across all twelve checkpoints.

## Sharing the calculation

Subtracting a checkpoint's delay from the requested minute leaves a
common time coordinate. Each wave contributes to just five bins in this
coordinate. The specialist adds all contributions before rounding and
pads the resulting profile with zeros. A slice shifted by a checkpoint's
delay therefore gives that checkpoint's complete forecast. Changing
one delay replaces one slice. Changing a wave rebuilds the profile and
all twelve slices. The model assumes the same arrival spread everywhere.
Checkpoint-specific spreads would require separate profiles.

In the ordinary stream, the initial plan and two wave transfers require
three profile builds. That is 120 weighted additions and at most 126
rounding operations, since the last generated release is at most minute
37. The 6,068 requested positions still require lookups. Slice copying,
change detection, tuple construction and ranking also cost work.

A second shortcut applies to any deterministic ranking with the same
tie rule. Cache the answer under the complete ordered tuple of displayed
scores within one call. Equal tuples imply the same comparison for every
pair of positions, even if the requests or unrounded scores differ.
Sorting ascending positions stably by decreasing score handles duplicates.
The cache compares values exactly and retains at most one vector per
frame. It gains little when every projection changes.

A general runtime could reuse smaller blocks when only a comparison
pane changes. Keep the best twelve local positions per unchanged block.
Any discarded position already trails twelve positions in its own block.
Merge the survivors by score and current absolute position, adjusting
offsets if blocks move. This adds metadata and merging work, so the
implementation here uses full vectors for these small views.

Run check.py without arguments. It compares every result with fresh
evaluation, checks ties and overlapping waves, and exercises both ends
of the time range, repeated positions and retained replies.
