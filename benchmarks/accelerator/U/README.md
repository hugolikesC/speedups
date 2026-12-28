# Shortlisting evenly matched league fixtures

A broadcaster can prepare eight preview cards from a list of proposed fixtures. The desk wants close contests, with earlier offers preferred within a grade. A fixture offered in two broadcast windows occupies two positions. The answer for every refresh is eight zero-based positions in priority order.

## Data and scoring

Club numbers are distinct integers from 0 through 31. Each represented club has three fields with its decimal number as a suffix. For example, g7 counts games played, p7 holds league points and r7 gives a preseason forecast in basis points of available points. Games range from 0 to 1,000, points from 0 to three times games and forecasts from 0 to 10,000. Each item is 32 times the home club number plus the away club number. The clubs must be different and both must be represented. Replacements take effect together before ranking.

A win earns three points and a draw earns one. Form measures the share of available points earned on a 10,000-point scale. Until a club has played five games, the forecast supplies the missing games at its expected rate. With two games played, four points and a forecast of 6,000, the adjusted share is the equivalent of 4 plus 5.4 points out of 15. The rounded form is 6,267. Rounding is to the nearest integer with halves rounded up. At zero games only the forecast matters. From game five onward the forecast drops out.

The raw score is 10,000 minus the absolute difference in forms. Gaps of at most 500, 1,000, 2,000 and 3,000 receive grades 5, 4, 3 and 2 respectively, taking the first matching band. Larger gaps receive grade 1. Within a grade the precise gap has no further effect.

## Workloads

Both streams simulate two 12-club divisions with seeded schedules and results.

* The ordinary desk keeps the same proposal board open through quiet refreshes and occasional results. Every six refreshes it switches for two requests to the other division, first reviewing 66 offers and then the full 132. Results can arrive for a division while its board is closed.
* The adverse desk revises an interdivision cup proposal list after each complete round of both divisions. All clubs play and a fresh selection of pairings arrives in a new order. Eight proposals also appear in another window. Both changed form and reordered positions can invalidate saved work.

## Specialist and transfer

The specialist computes one form per club. It applies a whole batch before recomputing each affected club once. Only a change in rounded form invalidates an entry that used that club. This handles changes to unused forecasts, changes of scoring branch and multiple edits to one record.

A scan places positions into grade buckets in arrival order. Once eight grade-5 positions exist, they are final. Every later position either scores lower or loses the tie. If the scan runs out of offers first, it takes positions from successive buckets in descending grade order.

Up to three recently used scans retain their replies, the examined item sequences and a bit mask covering both clubs in every examined position, including losing offers. Invalidations run even on inactive entries. An identical examined prefix with unchanged forms proves the same decisions through the eighth maximum, whatever follows. An exhausted scan without eight maxima requires equality of the entire board because appending a stronger offer could change the reply. Comparisons use exact tuple values. All state is local to one call.

A general ranking runtime could accept a proven upper bound on the final grade and a position-based tie rule. It could record dependencies only through the last necessary position, retaining rejected candidates' reads too. Versioning shared intermediate results by value would allow changes below a rounding threshold to stop there. Opaque callbacks can instead track every field read in that prefix. Without a valid bound or with ties favoring later positions, this early exit is unsafe.

Setup reads all records. Each refresh pays for replacements, affected forms, invalidation of at most three entries and exact sequence comparisons. Prefix slicing and comparison can cost linear work. A miss scans up to the entire board and uses linear temporary space. Frequent reordering, widespread form changes or scarce maximum grades can leave little opportunity for reuse.

Run `python3 -B check.py` for the two visible seeds, independent fractional scoring, full sorting, a hand-ranked example and focused boundary and cache checks.
