# Reusing a timetable page after a jump

The integer report evaluator can jump over many departures at once. A later request inside that jump can be much more expensive than a step at the frontier. In the test below, 128 consecutive seconds have the same complete answer. The evaluator constructs 128 separate copies and searches every route at each second.

## Reproduction

Run `python3 -B audit.py trial.py improved.py` with the two trusted modules. The audit checks the full output of `direct` and `improved` against an independent calculation, including tuple structure, exact scalar types, duplicate positions and ordering. It checks both sets of saved replies again after all jobs. A mismatch raises an exception.

For departures the reference walks each route in input order and selects the first record strictly after the query. For wrapping it counts full columns and rounds the number of lines up. For shipping it rounds the waste allowance separately before subtracting stock. For audio it compares the scaled sample numerator with the clip boundaries before integer division.

The run covered 148 jobs, 2,562 report pages and 137,264 row answers per method. All matched. The timetable tests include all 70 nondecreasing routes of up to four departures at seconds 2, 3, 5 and 7, with platform numbers descending across ties. Each of the 120 permutations of five cursor positions is followed by boundary probes and repeats. Other jobs exercise empty inputs, large translations of the width coordinate, mixed fast and slow rows, negative rounding offsets, the seven and eight row packing threshold, short fixed-point bands and signed lane limits.

## Where the repeated work occurs

Route i has departures at 1800j + 3i seconds for j from 1 through 16. There are 32 routes numbered from zero. The cursor visits 0, jumps to 30,000, then moves backward from 13,500 through 13,373 one second at a time. Four exact repeats finish the job. A second job reverses both the initial jump and the direction of the short steps.

The seventh departure across all routes has passed by 12,693. The earliest eighth departure is at 14,400. Every integer position in the half-open interval [12693, 14400) therefore returns exactly the eighth departure on every route.

The jump takes every route past multiple ranks. The evaluator records when each route left the initial rank and when it reached the destination rank. On a rewind inside this gap, the requested position lies between those two events for every route. The saved endpoints cannot supply any of the intermediate records. The evaluator searches each route again, patches a fresh page and saves that answer under the exact second. The next distinct second takes the same path.

The table compares the evaluator with a small demonstration that keeps the latest interval of validity alongside exact replies.

| Stream | Requests | Page objects retained by evaluator | Page objects retained by demonstration | Evaluator route searches | Demonstration route searches |
|---|---:|---:|---:|---:|---:|
| Jump forward and rewind | 134 | 130 | 3 | 4,160 | 96 |
| Jump backward and rewind | 134 | 130 | 3 | 4,160 | 96 |
| One expiry per step | 33 | 33 | 33 | 32 | 1,056 |

The audit counts live page objects by identity and counts the demonstration's binary searches. Evaluator searches follow from the control flow. Each jump job needs 32 initial rank searches, 32 searches after failed adjacent guesses and 128 × 32 searches inside the gap. The last four requests hit the exact cache. The returned pages therefore hold 4,160 row slots in each jump job, versus 96 when identical pages are shared. Both outer tuples still contain 134 references.

## A targeted change

After locating a departure, the immediately preceding departure time is an inclusive lower bound. The selected departure time is an exclusive upper bound. Missing ends are unbounded. The strict search skips all ties at the cursor. Intersecting these intervals over the rows gives a range where the entire immutable page can be returned again. The demonstration recomputes all rows on an interval miss. It needs just three builds for either jump.

The control case gives each route a single departure at a different second from 1 to 32. Moving from 0 through 32 changes one row per step. Here the existing frontier accepts every adjacent guess. Rebuilding the full intersection on each change wastes work.

A more selective implementation could retain just the last page repaired inside a gap and check its bounds before walking that gap again. Start with the two enclosing page starts in the sweep coordinate. A row still on its old value limits the upper end to its expiry. A row already on its destination value raises the lower end to its arrival. For an intermediate rank, intersect with the adjacent event times found during the search. Rows whose first change is at or beyond the right page start add no restriction. This keeps the regular frontier intact and needs only two bounds and one page reference beyond the existing history. Alternating between disjoint gaps can still defeat a single saved interval.

The same issue can arise in a text editor displaying the next annotation on several tracks. Jumping to the end and then moving within one paragraph may leave every next marker unchanged. The counts here describe the constructed streams. They exclude the cost of interval tests, bookkeeping and allocation and give no elapsed performance guarantee.
