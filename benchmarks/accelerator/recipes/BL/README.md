# Preview museum labels on gallery screens

Staff preview labels for a poster exhibition. Each save supplies a complete
catalogue export and an ordered list of screens to preview. The reply for
each screen is its exhibit title, a line feed and the selected caption,
all as bytes. A detailed view falls back to the short caption when the
longer copy is missing. An unassigned screen returns empty bytes. Duplicate
requests stay in order, including a close-up of a screen already on the wall.

## Input

The setup gives fixed counts of exhibits and screens. Each export starts
with a `gallery-sheet-v1` header line. Tab-separated exhibit rows come first,
then display rows. Each group has consecutive IDs starting at zero.

* An `exhibit` row has its ID, title, short caption and optional detailed caption.
* A `display` row has its ID, exhibit ID or an empty field, and either `short` or `detail`.

Every line ends in LF. Fields contain no tabs or line breaks. IDs and
requests refer to existing rows. The local stream follows one wall through
label edits, reassignment, mode changes and repeated exports. The turnover
stream loads a fresh selection of posters and screen assignments each time.

## Combining the operations

The direct version splits the export into lines and opens only the rows
needed for the previews. The integrated version uses `documents` to parse
the changing fields of every complete interior row. The header and final
LF ensure that all data rows are interior. A fragment retains its unfinished
ends as bytes. If both fragments contain a line feed, joining their inner
ends completes exactly one row. Otherwise the fragment without a line feed
extends one end. This works even for cuts inside a multibyte title.

The first field tuple initializes `queries`. On each later export we compare
the tuples and submit only changed fields, even for an empty request list.
A screen asks for a label only when assigned. A detailed label asks for
the short version only when its own text is empty. Adding detailed text
can therefore change the dependencies even if the visible text stays the
same. Several screens can share a label answer.

Local edits can leave both document blocks and requested labels reusable.
Finding matching bytes, joining tuples, comparing fields and tracking reads
all cost work. A new selection can invalidate most of the saved answers.
For a small preview, the direct approach only parses fields in a few rows.
