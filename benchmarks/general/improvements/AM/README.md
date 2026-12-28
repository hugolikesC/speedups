# Index the part of an immutable version that queries reach

A dashboard can issue hundreds of different queries about the same small
part of a long history. A prefix sum over the entire version then spends
most of its work on entries that no request touches. A local prefix sum
can answer all those intervals. Its coverage can be chosen online.

`improved(payload)` accepts a kind, a collection of immutable integer tuples
and an ordered sequence of requests. Each version number names one stable
tuple. The function returns all replies as a tuple in request order. It
inspects one request at a time and keeps no state across calls.

## What changes

The one-resident admission policy can cancel demand for two interleaved
versions. The independent per-version scan budget avoids cancellation and
buys a whole index once demand passes a version's price. The method here
keeps separate accounts and adds a choice of **how much to index**.
It uses the existing prefix sums, last-position dictionaries and two-digit
successor tables. Partial coverage and the rules for extending it determine
when those full tables are needed.

For arrays of length n, track twice the direct work already charged on that
version. Call this value C. Indexed answers earn no credit. Skip empty
requests. On an uncovered request, apply the first rule that fits.

1. If C reaches n, build the full index.
2. If C covers at least 256 entries, covers the request and is at least
   twice the length of any existing partial index, build a replacement
   covering C entries.
3. Otherwise scan directly and increase C by twice the scan charge.

The factor two and the 256-entry minimum for partial construction are
heuristics. Each version keeps at most one current region. Through 256
versions, two short slot arrays hold full indexes and counters. Beyond
that, sparse dictionaries allocate slots on first access.

**Interval sums.** Charge the width of the half-open interval. Center a
new region around the current request, shifting excess padding inward at
either end. For a region beginning at L, prefix entry j sums the j entries
starting at L. Subtract entries at offsets a−L and b−L, taking the latter
minus the former. The omitted prefix before L cancels exactly.

**Recent events.** Anchor the region at the end of the version. Record
each code's last absolute position by visiting the region in forward
order. A suffix beginning within the region contains the code exactly
when its last position is at least the requested start. A missing code
uses −1. Direct searches below 256 entries charge the slice width.
Longer searches use tuple index lookup and charge only the entries through
the first hit, or the full width on a miss.

## Why a small region can suffice

Consider one version with nonempty requests all lying in some interval of
length m. The algorithm does not know m. A sum region of length at least
2m covers that whole interval. For a request of width w, each side gets
at least m−w spare entries before clipping, enough for any position of the
request inside the interval. Clipping only removes space outside the data.
A suffix region of length m already suffices.

Once C reaches the larger of 256 and 4m, an uncovered request can always
buy a sufficient region. Any insufficient old region has length below 2m
and can therefore double. Reaching n also permits a full build. Each scan
adds at most m to the direct charge D, so even the last scan gives

`D ≤ min(n/2, max(128, 2m)) + m`.

Successive partial lengths at least double. Their sum is at most twice
the largest, hence at most 4D. A final full build costs at most another
2D entries. With q requests this bounds array work by O(q + m + 256)
for that version, including copying, building and releasing the indexes.
This assumes bounded-cost integer operations and expected constant-time
dictionary access. Large integers or many hash collisions change the cost.

## Walks with at most 255 transitions

The useful unit of coverage is a starting vertex. A path can leave any
contiguous interval immediately. For more than 256 vertices, charge each
start for its direct steps. If another query would bring that count to
256 or more, store the 256 destinations for steps 0 through 255 from that
start. Each entry follows one link from the preceding entry, so induction
gives the exact destination even on cycles. Zero steps, single links and
fixed points have constant-cost shortcuts.

Before a dense build, r active starts can cost at most 510r transitions
apart from constant work per request. Each pays at most 255 direct steps
and 255 more to build one row. The next unresolved walk after 30n charged
transitions buys the dense table. The last charge can overshoot by at most
254. For n at most 256, skip path rows and use byte translation after
floor((256 + n) / 2) direct steps. This lower threshold assumes bulk
composition is cheap for byte-sized vertex numbers.

The dense table writes the step count as 16h + l. It applies l links and
then h jumps of length 16. Each new row composes the previous row with a
fixed stride. Equal consecutive rows imply every further row for that
stride is equal by the same recurrence. Those rows can share storage.
There are at most 29 new compositions of n entries, plus identity and
input representation. Row equality checks can add linear work per row.

## Checked examples and a loss

After comparing plain tuples, `check.py` repeats four jobs with a tuple
subclass that counts entries accessed through iteration, slicing, indexing
and searches. It verifies the total in each cell. The two terms break
that total into direct work and index construction. For arrays these
are entries searched or summed and entries fed to index builders. For
walks they count link traversals. Every example uses one version.

| Example | Requests | Per-version full index budget | Partial coverage |
| --- | --- | --- | --- |
| Nearby sums | 64 | 8,192 + 8,192 | 256 + 512 |
| Absent codes in a tail | 64 | 8,192 + 8,192 | 256 + 512 |
| Three walk origins | 128 | 24,512 + 0 | 387 + 765 |
| Late purchase | 4 | 3,073 + 0 | 2,048 + 6,144 |

In the first two jobs, 256-entry requests on 8,192 entries fit the region
built on request two. The sums vary their starts across 129 possible
offsets. The suffix searches vary their absent codes. The full budget
scans 32 times before buying. Build-on-reuse scans once and indexes 8,192
entries. Single-resident admission keeps scanning on both jobs.

Slice reads count once in the table. The sums copy 768 slice entries
versus 8,192 for the full budget. The suffixes copy 512 versus 8,192.
The local prefix stores 513 totals and
the local suffix records 512 positions. The walk lengths run from 128 to
255 on an 8,192-vertex ring. The first three cost 128 + 129 + 130 links,
then three rows store 768 destinations and serve 125 requests.

The last job queries a 4,096-entry array over [0, 1024), [1024, 2048),
[3072, 4096) and [0, 1). The second query buys a partial index. The third
misses and funds a full index just before the job stops. The full budget
keeps scanning and wins on entry counts. Far-apart clusters can also force
repeated replacement. On dense jobs the extra checks may save no work.
Multiple retained versions can use more memory than a single resident.
These counts omit interpreter and allocation costs and imply no timing
result.

A text editor could use the same coverage rule for line-break counts in
a viewport over an immutable document snapshot. A local prefix over
line-break indicators answers any span in the viewport. Edits require a
new version or separate invalidation.

Run `python3 -B check.py trial.py competitor.py` with the two reviewed
modules as arguments. The checks compare every reply and its type with
direct evaluation on both example seeds, reversed requests, boundary
cases, the four jobs above and every supported step count. Earlier reply
tuples are checked again after subsequent calls.
