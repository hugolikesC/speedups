# Freight platform offers

A dispatcher compares proposed unloading windows at 24 freight terminals. Each terminal supplies an occupancy board and eight requests. Each proposal asks what the terminal could offer against its current bookings. Proposals are alternatives. Accepting one would require a new booking and another snapshot. The result preserves the order and multiplicity of all requests.

## Timetable and result

Each nonnegative 63-bit item contains the entire query, so a frame has no external fields or updates. A board covers sixteen quarter-hour slots on three platforms. Bit positions start at zero.

| Bits | Meaning |
| --- | --- |
| 0–47 | Occupied slots. Bit `3*t + p - 1` is set when platform `p` is busy in slot `t`. |
| 48–51 | Required consecutive slots minus one |
| 52–55 | Earliest start slot |
| 56–59 | Exclusive finish deadline minus one |
| 60–62 | Eligible platforms as a mask, with bit zero for platform one |

An offer uses a single eligible platform throughout the stay and may finish exactly at the deadline. Choose the earliest feasible start, breaking ties by smaller platform number. The score is four times the wait from the earliest start in slots plus the platform number. Zero denotes no offer, including a zero eligibility mask or a window shorter than the stay. The second stage rounds the wait up to half hours, retaining the low two platform bits. Zero stays zero.

For example, a train is ready in slot 2 and needs two slots by the end of slot 7. It can use platforms 1 and 2. Platform 1 is booked in slots 2 through 4 and platform 2 in slot 2. All later slots are free. The train can start on platform 2 in slot 3. Its score and displayed code are both 6. Extending the second booking through slot 3 moves the start to slot 4 and the score to 10. The displayed code remains 6 because both waits fit the first half hour.

## Streams

Each stream has 28 snapshots of 192 proposals. The ordinary view covers a fixed four-hour period. Each refresh is quiet or revises up to two terminal bookings and up to five individual requests. A booking edit can affect all eight proposals at its terminal. At most 21 positions change in a refresh.

The adverse view advances one quarter hour per refresh during a busy period. Each board drops the oldest slot and adds a new one, with additional booking edits possible. Surviving requests move with the time origin, sometimes with a delay. Older and withdrawn requests are replaced. A changed origin can invalidate the packed integer even when the useful part of a timetable has stayed the same.

## Competing implementation

The direct score tests one full stay mask at a time in start and platform order. The specialist first compares the entire frame by value with its predecessor. An equal tuple has the same immutable answer. For a changed frame it normally maps each packed integer through a fresh per-job dictionary of final offers. This also handles repeats at different positions.

On a miss, the specialist moves the earliest start to slot zero and retains just eligible free slots before the deadline. A mask of `n` consecutive three-bit groups is built by multiplying the eligibility bits by a precomputed one in every third position for width `n`. The 17 width masks and 16 dictionaries indexed by dwell time are constructed inside each call. A window too short for the stay or with no eligible platform immediately returns zero.

The remaining key consists of the dwell time and the relative free bits. Everything outside this mask is unavailable. Trailing unavailable slots are equivalent to the end of the window. Two equal keys therefore admit exactly the same relative starts on the same platforms. The waiting time, tie break and displayed offer all follow from those starts.

For a new key, one bit initially denotes one available slot. If a bit denotes a run of length `c`, intersecting with a copy shifted right by `3*s` tests a second such run starting `s` slots later on the same platform. Choosing `s` as the smaller of `c` and the remaining length makes those runs touch or overlap. The intersection now describes exactly the starts of runs of length `c + s`. At most four intersections cover any permitted stay. The lowest surviving bit identifies the earliest wait and smallest platform. The specialist computes the rounded result directly and caches it, including zero for failure.

The raw dictionary grows by one entry per miss. After the first batch, if more than half of a batch misses, the next three changed batches go straight to relative windows. A repeated full batch ends this bypass early. This bounds the delay before probing for renewed exact reuse. The policy affects work only. It can miss a return to stable inputs or spend extra effort on novel ones.

## Transfer and limits

A general runtime can cache the final result of a pure pipeline and let an application supply a cheaper, sufficient key for use on raw misses. Here that key removes an absolute origin, irrelevant time ranges and inaccessible lanes. A runtime needs a guarantee that equal keys imply equal observable results. Reporting an absolute clock time would violate this guarantee unless the origin were restored on output. Committing bookings between requests would also change the problem.

Tuple equality can scan a long common prefix. A changed batch still requires ordered output and a pass over all positions. Under ordinary dictionary costs, work is linear in the number of input positions for these bounded boards. Both caches can grow linearly within one job, in addition to output storage. When nearly every relative window is new, projection, hashing and storage may cost more than a direct search that succeeds on its first try.

## Checks

`check.py` checks seeds 1 and 2, direct and specialist results, an independent lane-by-lane scan, hand-calculated offers, and all 4,096 combinations of arrival, duration and deadline with varying calendars and eligibility. It checks complete replies, types, size bounds, repeatability and unchanged inputs.

On these two seeds the ordinary streams changed 190 and 272 positions out of 5,184 adjacent comparisons each. Both rolling streams changed all 5,184 positions. Their 5,376 requests contained 5,268 and 5,313 distinct packed integers, respectively. After excluding impossible widths and empty eligibility masks, the independent scan counted 1,359 and 1,386 distinct relative keys. These counts describe the test data. They do not establish a runtime improvement.
