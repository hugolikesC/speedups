# Order render passes after an edit

An animation studio receives a complete exposure sheet for each proposed
cut. Each ASCII byte from A to Z assigns one frame to a shot. A shot can
be absent or occupy one contiguous run. Its source animation starts at
frame 1. The setup lists each shot's requested outgoing dissolve length
and the lengths of its finished background, mist and reflections passes.
All lengths are nonnegative frame counts within the query integer range,
including any extensions. The setup stays fixed while comparing cuts.

A dissolve keeps the outgoing animation running into the next shot for
at most that shot's length. The last shot gets no extension. For example,
with a three-frame dissolve, AAABB needs five frames of A. If the studio
has already rendered two, the background job covers frames 3 through 5.

Each reply lists all missing jobs as tuples of shot letter, pass name,
first frame and last frame, with both endpoints included. Longest jobs
come first. Ties use alphabetical shot and pass names. The local stream
trims individual shots and swaps adjacent takes. Turnover compares rough
cuts with different selections, lengths and orders.

## How the stages connect

The direct path scans runs and looks one run ahead. The document stage
uses the same scan. If a block boundary falls inside a run, merging adds
the lengths of the two touching pieces. Otherwise it concatenates the
records. This preserves the exact run list even with empty fragments.

The document output gives each shot's length and successor, using zero
and minus one respectively for missing values. Only changed entries go
to the query engine. A pass that is absent or fully covered even with
the longest possible dissolve needs no further reads. Other passes can
ask a shared question about the outgoing overlap. It reads the successor
ID and then that shot's length when present. Even an exchange of equally
long shots changes which length future edits should affect.

Reusing unchanged blocks and unaffected passes can help on local trims.
The first revision needs a full scan. Comparing fields, checking query
dependencies and sorting the entire queue still cost work, especially
for short sheets, cheap arithmetic or extensive rearrangements.
