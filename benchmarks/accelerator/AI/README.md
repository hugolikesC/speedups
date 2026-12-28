# Live soccer form across scoreboard panels

A league publishes provisional season statistics during play. A club
leading 2–1 gets a provisional win. Scoring again at 3–1 leaves that
outcome unchanged. When the match ends, the official totals replace
the provisional result in a single update.

## Requests and fields

The display format reserves club slots A through P, numbered from zero.
A feed contains nine fields per registered club, so at most fourteen
slots can be active within the field budget. Slots need not be consecutive.
For example, `A_hw`, `A_hd` and `A_hl` hold completed home wins, draws
and losses. The corresponding away suffixes are `aw`, `ad` and `al`.
Counts are nonnegative integers.

The suffix `side` is 0 when idle, 1 at home and 2 away. The live goals
for and against are `gf` and `ga`. Idle goal fields can retain the last
score. A live result counts once in the applicable home or away record
and once in the combined record. A home request can ignore the goals
during an away match, and conversely.

Each request for a registered club uses the integer
`15 * slot + 5 * split + metric`. Splits 0, 1 and 2 select combined,
home and away form. Metrics 0 through 4 are the win, draw, loss and
unbeaten percentages, then the share of available points earned.
Unbeaten means wins plus draws. A win earns three points and a draw
earns one, with three possible per match.

The first stage truncates a fraction to whole basis points. The second
rounds to whole percentages, with halves rounded up. A record without
games scores −1 and displays a dash encoded as 255. All replacements
take effect before a frame. Replies preserve every position and duplicate.

## Two feeds

* Three venue screens follow a live round in a twelve-club league. Each
  repeats the league ribbon and adds its own fixture comparison. The
  ribbon rotates through three splits every two refreshes. Goals append
  panels for the scoring match, interrupting the six-refresh cycle.
* A results archive replays 22 rounds from an empty table. At half time
  and full time it requests all fifteen figures for every club in fixture
  order. All clubs receive updates and each request appears once per frame.

## Competing implementation

The specialist groups changed fields by club. After all replacements it
adds the provisional result to a copy of that club's completed counts.
It compares each resulting win, draw and loss triple with the preceding
one. Those three integers determine all five percentages, independent of
the club or venue. Unchanged triples keep their display entries. Different
clubs reaching an identical triple share a single five-byte calculation.

For a numerator x and positive denominator n, adding floor(n/2) to
100x before integer division by n implements the same rounding as the
two stages. Truncation to basis points cannot cross a half-percentage
boundary because every such boundary is a whole number of basis points.
Each rate rounds independently. For example, seven wins and one loss
give 88 percent wins and 13 percent losses.

Request codes fit in 0 through 239 and display codes fit in one byte.
A 256-entry translation table therefore maps each current request string
to the exact ordered answer bytes. Converting those bytes to a tuple
restores ordinary integers. Identical complete byte strings reuse the
same immutable tuple. No particular order or period is required.

## Transfer to a general runtime

A runtime can retain a pure intermediate result and compare it after
its inputs change. Propagate changes to dependent operations only when
that result differs. In this application the intermediate value is the
effective record. Dependency tracking must still notice a change in
venue that makes previously ignored goal fields relevant.

For small integer domains a runtime can also maintain a table of final
outputs and translate an entire batch. It must establish that all codes
fit, refresh stale entries and evaluate missing entries before using them.
Wider values require another representation. Sparse requests may leave
many eagerly refreshed entries unused. Translation still visits every
position, and caching complete replies consumes space when orders vary.
Every cache here is local to one call.

Run `check.py` with Python 3.10 or later. It compares every reply against
fresh evaluation and checks the arithmetic independently using remainders.
On seeds 1 and 2 the live feed has 49 distinct records in each run.
The archive has 359 and 335 respectively. These counts include all three
splits of every registered club, including splits absent from a given
request. They exclude the cost of constructing records and answers.
