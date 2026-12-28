# Futsal league bulletin crew highlights

A local league displays a card for each requested fixture. Volunteers
can see when and where a match takes place, its score or scheduled
pairing, and instructions from the venue and match desk. The display
highlights calls to `@desk`, `@floor`, `@refs` and `@scores`.

Each reply contains the fixture key, the complete text and the ordered
crew mentions. Each mention gives the role without the at sign and the
half-open character span including it. Matching is case sensitive. A
word character before the at sign or after the role prevents a match.
Repeated calls and repeated cards keep their separate positions.

## From fixtures to highlights

The setup supplies field names and values. Each frame first adds or
replaces fields, then requests a tuple of fixture keys. A fixture stores
the week, two teams, a note, kickoff in minutes after midnight, a venue
key and a phase. The venue supplies a display name and a notice. Live
and final fixtures also need a pair of integer goal counts.

The watched calculation reads the fixture and follows its current
venue key. A court swap changes which notice matters. A scheduled
match ignores goal updates until it goes live. The first transformation
describes the pairing or score and determines the final result. The
second lays out the card, omitting empty instructions.

Search runs on those finished cards. A longer score or venue name can
shift every highlight even if the instructions stay the same. Equal
cards can reuse their search results. The direct version renders each
requested card afresh and uses ordinary regex matches on the same text.

## Two workflows

The live display follows five rounds on six courts. It pins the current
round above the full schedule. A court change, a score correction or a
new notice usually affects only part of the screen. The archive instead
loads 18 different matchdays with new fixtures and results on each page.
There is little repeated text at the complete-card level. Tracking field
reads, retaining old fields, comparing strings and constructing match
objects can then cost more than the work they avoid.

Run `check.py` with the package available. It checks both workflows and
a hand-calculated sequence with a court swap, an update during an empty
display, duplicate mentions, a new fixture and exact character offsets.
