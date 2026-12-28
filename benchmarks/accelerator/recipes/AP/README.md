# Model railway departure cards

A club prints one card per requested trip from each complete timetable export. A card such as `08:00 MILL P1 -> PIER` shows the departure time, origin, departure platform and destination. Station labels are uppercased. A trip can specify its own platform or inherit the origin's default. Each frame returns a tuple of byte strings in request order, including duplicates. An empty print request still commits timetable changes.

## Export format

Each frame contains an ASCII byte snapshot and a tuple of zero-based trip numbers. Rows use LF separators with no final LF. Fields use a single pipe with no quoting or embedded separators.

* The header gives the station count and trip count. Both stay fixed for the stream.
* Each station row gives a label and default platform.
* Each trip row gives a time, origin station number, destination station number and optional platform. Station and trip numbers refer to row positions within their respective sections. A blank last field leaves the final pipe in place.

The local stream follows a page of departures during platform changes, station renaming and timetable revisions. The turnover stream loads a fresh operating plan and selects a page each time.

## How the stages fit

The direct path splits the whole export, uppercases the station labels and renders requested rows by index. The document pipeline exploits the same fixed row widths in fields. Both separators end a field. Splitting a byte fragment preserves its first and last fields, including empty ones. At any cut the last field on the left joins the first on the right. All other fields stay in order. This also handles cuts inside station names and beside consecutive separators.

The first field tuple initializes the query engine. Each subsequent snapshot supplies only changed field positions as replacements. A trip question asks for the destination label and either the origin's default departure sign or its label alone with an explicit platform. Changing a blank platform to the current default can leave today's card identical. A later default change must leave that explicit assignment alone. Following the override field on each affected trip keeps those dependencies accurate.

Unchanged fragments can save splitting work, and several cards can share a station sign across revisions. Matching blocks, joining tuples, comparing field vectors and tracking questions all cost work. Short exports, cheap formatting and widespread edits can favor fresh calculation. The check compares all modes with a separate row parser and includes hand-calculated cards for an override, a route change and an edit without a print request.
