# Four editable query applications

Each module defines `cases(seed)` and `special(initial, count, compute)`.
The former returns a dictionary containing one named
`(initial, count, compute, frames)` stream for the
[wide validator](../F/README.md). The latter constructs an independent
application-specific implementation. Its `apply(edits, requests)` commits
every edit before returning a tuple in request order. Its `clear()` keeps
current inputs and discards reusable answers.

These are synthetic scenarios. Each uses a private `random.Random(seed)`.
The specialists assume validated inputs of the corresponding application
and use its fixed dimensions and semantics. They do not inspect the
callback, frames or future edits. Their work includes updating their own
representations. They provide a direct application comparison without
general callback, type or depth checking.

| Module | Label | Inputs | Questions | Frames | Requests | Max depth | Upper bound on question and frame pairs |
|---|---|---:|---:|---:|---:|---:|---:|
| one.py | catalog | 5,184 | 5,184 | 96 | 2,976 | 4 | 17,298 |
| two.py | rooms | 7,168 | 14,224 | 80 | 3,680 | 7 | 77,280 |
| three.py | weather | 13,056 | 12,288 | 80 | 4,320 | 16 | 61,440 |
| four.py | shuttle | 12,672 | 6,912 | 84 | 3,696 | 6 | 73,920 |

## Catalogue preview

A small preview page follows regional editions of a 192-item stationery
catalogue. Titles and details inherit separately through up to three
editions. A missing translation inherits from its parent. An empty detail
suppresses the inherited text. Layout settings choose hidden, title only
or full cards. Most edits touch just a few entries. Three language-pack
imports have no requests and affect subsequent previews.

The specialist resolves the fallback chain iteratively. An edit evicts
all cached entries for that product across editions and fields, or resets
the cache for a bulk import. Products have no dependencies on one another.
Each nonempty frame has 24 cards reaching up to seven questions each,
six extra lookups reaching up to three each and two repeated cards.

## Room availability

A schedule covers 112 rooms with 64 quarter-hour slots per day. The
one-byte codes F, B and H denote free, booked and held slots. Missing
entries are closed. The query asks for the first free slot within an
aligned window, or returns `None`. A binary tree visits its second half
only if its first half is full. A day change replaces the entire schedule.

One availability bit per slot suffices for the specialist. Intersecting
the room's mask with the requested interval and finding its lowest set
bit answers the query. Clearing answer caches leaves this schedule intact.
Even if every room is full, the 42 requested windows before duplicates
have at most 966 tree nodes in total per frame.

## Instrument packets

Each of 768 synthetic weather stations reports a packet of 16 wind
speeds in centimetres per second. Values are independent of earlier
packets. For a station's smoothing weight k from zero to three, combine
k parts previous output and 4−k parts current observation. Round to the
nearest integer with ties upward. A missing observation returns `None`
and restarts the filter at the next present value. Weight zero bypasses
earlier observations.

Every frame replaces all the packets it queries. This leaves little
scope for cross-frame reuse. Six checkpoint queries share prefixes with
the 48 latest-value queries. These stations cover at most 768 distinct
questions per frame. The specialist performs a forward pass over each
requested prefix and retains only the current observations and settings.

## Shuttle connections

Twelve lines have six legs each. At each of 96 readiness slots a local
profile gives the earliest arrival one stop further along the line.
An express profile can skip one stop. These profiles include waiting
and cancellations. They come from scanning a synthetic timetable backwards.
Taking an earlier connection to a stop always permits waiting there.
An unavailable service returns `None`. Arrival at slot 96 is valid at
the terminal and leaves no time to transfer.

A query chooses the earlier feasible terminal arrival, asking onward
questions at the actual connection times. With d legs left the number
of calls is at most 1 plus the bounds for d−1 and d−2 legs, starting
at zero and one. This gives at most 20 calls per request.

The specialist stores a time in one byte, using 255 for unavailable.
It composes whole rows with `bytearray.translate` and takes the earlier
result at each slot. Padding maps out-of-service connections to 255.
Editing a row invalidates that origin and all earlier boarding points
on the same line. The profile cache can do extra work when only one
readiness time is requested.

## Reproduce the checks

From this directory run the following command with Python 3.10+.

```sh
python3 -I -B -S -bb check.py
```

A staged copy can pass `--validator PATH` for the trusted `F/validate.py`.
The checker runs seeds 1 and 2 through the validator and independent
direct calculations. These overlay inherited copy, scan room slots,
apply a rounded innovation to the last uninterrupted observation run
and enumerate every feasible sequence of shuttle legs. It checks both
specialist instances across ordinary and split batches, reversed and
duplicated requests, empty requests, cache clears, and retained answers.
It also checks every question on the initial and final inputs. The
printed digest covers the generated data and reference replies.

These checks cover two fixed seeds. The streams illustrate access and
edit patterns and make no claim about their prevalence or performance.
