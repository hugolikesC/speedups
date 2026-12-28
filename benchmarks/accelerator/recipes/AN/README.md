# Print preview for a model railway timetable

A model railway club can post two sheets of departures. Each sheet holds
60 printed lines, each 24 columns wide. The editor exports complete byte
snapshots. A row contains a departure time, train number, station label and
platform. Each printable ASCII byte occupies one column. LF ends a row,
blank rows consume no paper, and a long row wraps before the next character
would exceed the width. Tabs, CR and multibyte text are outside this format.

Each reply gives the printed line count, sheet count and action. A preview
includes the visible part of a final unfinished row, but missing its LF puts
printing on hold. A finished schedule clears the board if empty, goes to
print if it fits, or needs revision if it exceeds two sheets. The editor
owns field validation. This check only handles layout and row termination.

For example, "08:00 01 Briar Meadow P1" just fits. Adding an s to Meadow
pushes the unchanged platform digit onto a second line. Counting only
characters inside the insertion would miss the wrap.

The direct path splits each snapshot on LF and rounds each row length up
to whole lines. The integrated path builds a weighted scan and applies
the first snapshot. For each later pair, bounds finds the longest common
prefix and then the longest disjoint common suffix. The old interval and
the corresponding new bytes go straight into scan.edit as one splice.

State zero means the start of a row. A printable byte at column zero or
24 starts a printed line and adds one to the score. LF resets the column
without charging for an extra line. A nonzero final column signals an
unfinished row, including a row ending exactly at column 24. Reusable scan
results depend on the incoming column. After the next LF the column is
independent of the edit, so later unchanged regions can often be reused.

Local snapshots include platform corrections, station edits, idle polls
and trial services caught partway through export. Turnover switches among
different operating sessions. Finding equal ends, building the scan and
maintaining its index all cost work. Scattered edits can put most of a
schedule inside the splice. A fresh split can be preferable for short
schedules or frequent replacements.
