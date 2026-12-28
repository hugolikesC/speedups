# Model railway platform cards

A club prints a weekend card for each platform on its model railway.
A timetable belongs to one loop. Each station on that loop assigns local
trains to platform 1 or 2. Express trains may use either platform or skip
the station, recorded as platform 0. Both services can share a platform.

A timetable is a byte string with at most 65535 completed lines. A line
starting with `L ` or `E ` counts as one local or express departure when
its line feed arrives. The space is required. Withdrawn services, headings
and notes do not count. A final unterminated line with a recognized prefix
sets a draft flag for the corresponding platforms.

Each frame replaces one half-open byte range in the current timetable of
one loop and optionally replaces station records on that loop. Both changes
take effect together. The reply contains every card in loop, station and
platform order. Each card gives the station label, platform, completed
departure count and draft flag.

## How the operations fit

Each loop has a six-state weighted scan. It remembers the start of a line,
a lone L or E, an ignored line, or either recognized service. A line feed
resets the state. It contributes 1 for a local departure and 65536 for an
express departure. The line limit keeps the two counters separate. The
terminal state identifies a draft. Removing the newline between two
departures can turn the second marker into ordinary text.

The scan receives the initial sheet once and subsequent byte edits at their
current offsets. Each resulting count and draft flag becomes a watched
field for that service. A card reads its station record and only the
services assigned to its platform. A retiming can leave both fields
unchanged. A platform swap can leave the printed totals equal while
changing which services the next update should affect.

## Workloads and limits

The local session edits four schedules in place. It retimes a departure,
changes a service and station label, appends and commits a draft, moves a
platform assignment and temporarily comments out a departure. The turnover
session imports complete replacement schedules and platform rosters.

The direct path counts line prefixes with byte-string operations and
rebuilds only the affected loop's cards. Both paths return all cards after
every edit. Small splices can preserve long stretches of the scan, while
a full import leaves little to reuse. State tables, edit tracking and
watch subscriptions may cost more than the built-in counts and small
card calculations. The example checks publication status only. It does
not validate running times or model train movements.
