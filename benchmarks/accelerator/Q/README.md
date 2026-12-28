# Three-stop warehouse picking

A dispatcher needs a time allowance for each proposed cart assignment.
The packing sequence fixes the order of three picks. Each request packs
the cart's current location followed by the three stops into a 32-bit
unsigned integer, most significant byte first. The upper four bits of
each byte name aisle 0 through 15. The lower four encode bay 1 through
16 as the bay number minus one. There is no order ID in the key.

## Travel and scheduling

Times are integer tenths of a second. Each aisle i has four fields.

| Field | Meaning | Domain |
|---|---|---|
| `pace_i` | Time per bay of travel | 1 through 36,000 |
| `front_i` | Delay to enter or leave at the front | 0 through 36,000 or −1 for closed |
| `rear_i` | Delay to enter or leave at the rear | 0 through 36,000 |
| `pick_i` | Handling time per pick | 0 through 36,000 |

The suffix i is the decimal aisle number. Front and rear cross aisles
are at bay coordinates 0 and 17. Moving across either costs 20 units per
aisle traversed. Within one aisle the cart travels directly. Otherwise it
uses the cheaper permitted crossing, including the approach walks and
both access delays. A closed front entrance rules out that crossing.
The direct scorer can skip reading rear delays when the front cost is
already at most the rear walking time, since delays are nonnegative.

The score adds three travel times and handling at each destination, even
on repeated visits. The output is the number of ten-second slots needed,
rounded up once for the complete assignment. Each frame applies its
replacements first, then returns every answer in request order.

For example, let every pace be 10, every delay zero and every pick cost
50. Route `0x0001111F` starts in aisle 0 at bay 1. It picks in aisle 0
at bay 2 and in aisle 1 at bays 2 and 16. Travel costs 10 + 60 + 140.
Adding 150 for handling gives 360, or four slots. Closing the front of
aisle 0 raises the middle leg to 320 and the allowance to seven slots.

## Reusing parts of different requests

The specialist tabulates the cost from each bin to each end of its
aisle. A blocked entrance gets a cost greater than the maximum legal
rear route. A pair of bins in different aisles therefore needs two sums,
a minimum and the cross-aisle term. All travel costs are symmetric.

Three overlapping two-byte keys identify the legs. On a miss the
specialist stores the distance under both orientations and records the
key at both endpoint aisles. Changing either aisle's travel fields removes
both entries before the next read. A leftover reference at the opposite
endpoint can only cause another removal. Handling times stay separate,
so a handling edit preserves every travel result. Setup is local to one
job. At most 65,536 directed legs can be stored.

If at least eight aisles change travel settings together, the specialist
clears the cache and uses the bin tables directly for that frame. Under
uniform independent endpoints, changing half the aisles touches three
quarters of pairs. This cutoff is a heuristic. A concentrated workload
can still reuse many legs during such a frame.

A reusable runtime could memoize pure calls on projected arguments such
as a pair of locations and invalidate them by the fields they read. This
requires access to the subcall boundaries. Sharing reversed arguments
also requires a symmetry guarantee. The complete order lacks that
symmetry because reversing it changes which three stops incur handling.

## Checks

Run `python3 -B check.py` with Python 3.10 or later. Checks cover direct
replay, an independent enumeration of legal crossings, the hand example,
extreme settings, edit batches, output types and input preservation.

Ordinary waves draw most stops from 48 popular bins and change a few
settings. Adverse waves use all 256 bins and reconfigure many aisles.

| Seed | Stream | Orders | Distinct orders | Legs | Distinct legs by aisle revision |
|---:|---|---:|---:|---:|---:|
| 1 | Ordinary | 6,374 | 6,128 | 19,122 | 4,620 |
| 1 | Adverse | 6,301 | 6,109 | 18,903 | 18,070 |
| 2 | Ordinary | 6,081 | 5,869 | 18,243 | 4,774 |
| 2 | Adverse | 6,181 | 6,004 | 18,543 | 17,740 |

The last column counts unordered bin pairs together with the revisions
of both endpoints' travel fields. It describes potential sharing. Cache
clears and bypasses can require more calculations. No timing is measured.
