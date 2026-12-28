# Fitting chart annotations above changing bars

These jobs use the booking operation from trial AH for a spatial problem.
A chart editor previews rectangular badges along the top edge of a bar
chart. Bars rise from the bottom. Each cell stores the free height above one
hourly bar on a grid 24 units tall. A row gives the left guide, exclusive
right guide, badge height and badge width. The preview returns the leftmost
column where the whole badge fits between its guides without covering a
bar, or `None`. Equal clearance suffices.

The previews are alternatives. They do not occupy space or displace one
another. A change replaces the free height of one column. The output
contains the initial preview tuple, a complete tuple after every edit
including repeated values, and the final clearances.

## Traffic

The ordinary chart shows seven days with eight previews per day. Daytime
bars generally leave less room than overnight bars. The adverse chart
shows a single busy promotion day. All previews search within the same
24 columns, so a revision can affect many placements.
The short chart also leaves less work to amortize setting up an index.

Each job has 56 previews and 48 revisions. Each preview spans 10 to 20
hours within one day. Badges are 4 to 8 columns wide and 2 to 6 units
high. The different chart sizes, shared badge dimensions and longer
search windows distinguish these requests from short scheduling queries.

## Specialist

`special` handles booking payloads. For each requested height it builds an
integer bitmap of columns with enough clearance. A bit at position x in a
run bitmap means a run of a given width fits starting at x. Intersecting
the bitmap with a copy shifted right by d extends the run by d columns
whenever d is at most the current width. Doubling and a final shorter
extension cover any positive width. A mask limits each preview to its
allowed starts. The lowest remaining bit gives the first fit.

After an edit, only heights between the old and new clearances, excluding
the lower endpoint, can change eligibility. For those heights the method
rebuilds run bitmaps and revisits previews whose legal starts intersect
the changed bits. It never inspects a future revision. It copies a new
frame only when an answer changes.

Setup scans the columns once per relevant height and builds one start mask
per preview. Updates test every height and can revisit every size and row.
Integer operations grow with chart width. Many distinct sizes, long charts
or a small number of edits can make the bitmap approach expensive.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or newer.
The checker compares complete ordered frames, exact types and final cells
against a separate placement search for both seeds and small edge cases.
