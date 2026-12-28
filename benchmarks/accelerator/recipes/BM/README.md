# Which gallery labels need trimming first?

A museum copy desk reviews electronic displays for a textile collection. The
same exhibit can appear on several screens. Staff need a separate work item
for each screen because the available space and current caption can differ.

Each immutable record holds a display number, gallery, exhibit number and
a panel tuple of columns, rows and caption text. Display numbers are fixed
zero-based positions in the opening catalogue. Each batch replaces complete
records, at most once per display, in any order. An empty batch shows the
current queue. The local stream switches between short and extended captions
within one gallery. The turnover stream features new exhibits across galleries.

The display uses a fixed character grid. Captions contain printable ASCII
words separated by spaces. Every word fits on a line by itself. Pack as many
whole words per line as possible with one space between them. Subtract the
available rows from the lines used. A negative score gives the number of spare
rows by magnitude. Each reply lists the k highest scores, breaking ties by
smaller display number. Staff see display number, gallery, exhibit number and
signed score for each selection, including spare capacity if the queue reaches
that far.

The map key is the whole panel tuple. Equal panels always give the same line
count and row budget. The opening scores initialize the ranking. Later batches
pair each mapped score with the display number from its own replacement
record. This preserves separate positions even for identical panels. Staff
also see updated exhibit details when a replacement leaves its score unchanged.

The ordinary Python path caches panel measurements for up to one entry per
display on a least recently used basis and sorts all display positions after
each batch. Both paths build their state afresh for each run. The ranking
index can keep leading positions through small edits. Large batches can
require a new selection. When captions rarely recur, key handling, index
maintenance and building the replacement pairs can cost more than the work
saved. Both paths still assemble the full staff queue after every batch.
