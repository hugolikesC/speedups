# First pending photo in a metadata queue

A photo can need separate captions and keywords for its source album and
several publication feeds. The catalog holds one pending entry per photo
and group, oldest first. A dashboard asks for the first row index in each
requested queue. A lookup leaves the queue unchanged. Repeated requests
return the same index and an empty queue returns -1.

Each row contains four nonnegative integers in order.

1. The photo number can recur across groups.
2. The group number identifies one album or feed.
3. The group's default service tier applies to every photo in the group.
4. The editor's minimum tier follows a photo across all its groups.

Tiers 0 through 4 represent weekly, two-day, same-day, two-hour and
15-minute service. A higher tier takes precedence. The queue number is
five times the group number plus the higher of the two tiers. For example,
a photo with minimum tier 3 in group 7 at default tier 1 belongs to queue
38. An earlier row in that queue still takes priority. Requests use these
queue numbers and results follow request order. Any signed request with
no matching queue returns -1.

## Inputs

Both request lists use the same synthetic snapshot of 512 photos.
Each photo belongs to one album and one of ten feeds, with a one in four
chance of a second distinct feed. One photo in five on average gets an
explicit minimum tier above zero. Each block of five groups receives
all five service tiers in a seeded rotation.

The first 448 photos enter established albums. The last 64 enter nine
new albums. A tenth new album has no pending entries. The ordinary
dashboard checks default queues for 20 established albums, ten feeds
and the empty album. The adverse audit checks every eligible tier in
the ten new albums. Matches occur late in catalog order and some queues
can be empty. Both lists come from the group roster.

## Baseline and checks

The baseline builds a dictionary of first positions in one forward pass,
then looks up each request. With R rows, Q requests and K distinct queues,
this costs expected O(R + Q) work and O(K) extra storage beyond the answers.
The dictionary is rebuilt on every call, even when a short scan would
suffice. The snapshot and its order must remain fixed during a call.

Run `python3 -B check.py` here with Python 3.10 or later. The check
decodes requested group and tier independently, scans for the earliest
eligible row and verifies complete ordered answers and their types.
