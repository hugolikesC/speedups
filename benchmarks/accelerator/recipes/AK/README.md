# Platform cards for a model railway club

The club has five card holders at its operating desk. Each revision fills
them with the stations that have the most scheduled calls. The busiest
station goes first. Ties follow the fixed roster order, including stations
with zero calls. A revision returns the entire board as a tuple of strings
such as `OAK  OAK JUNCTION  P2`. The outer tuple keeps every board in order.

## Inputs and rules

Setup supplies a roster and the number of holders, from one through the
roster size. Each roster row gives a distinct three-letter uppercase ASCII
code, a printed label, a usual platform and an optional temporary platform.
Platforms are positive integers. A temporary platform takes precedence
until cleared with `None`.

Each frame pairs a complete byte timetable with field replacements.
A line such as `Train T017 OAK 0930 HIL 0934` has a header pair followed
by station and time pairs. Tokens use ASCII whitespace. Train IDs start
with T followed by digits and times have four digits. Only station codes
can match the vocabulary. Every occurrence counts once. An empty timetable
is valid. Edits to `.label`, `.usual` and `.temporary` use the station code
as a prefix and persist even while that station has no card.

## How the stages connect

The ordinary implementation counts the first token of every pair with
`Counter` and sorts roster positions by count. The header word cannot win
a slot because it is outside the roster.

The integrated version gives `words` the same fixed codes in roster order.
Its winning IDs are the distinct requests to `watch`, in display order.
The watch reads each station's label and temporary assignment. It consults
the usual assignment only when needed. The `then` step prints the code,
uppercase name and platform. Both versions apply the current edits before
rendering the cards.

Local revisions replace at most one train and edit one station setting.
The word index can reuse unchanged timetable regions, and a station can
keep its card through edits to other stations. Turnover redraws the
timetable with a featured line and edits one field per station. Widespread
changes can require fresh counts and new cards. Comparing snapshots,
building indexes and tracking reads can cost more than splitting bytes
and formatting a few short strings.
