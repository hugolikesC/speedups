# When a stock report pays for every gap

A dashboard can ask for the latest inventory first and the full trend next.
The order alone can turn a chronological sweep into a failed speculative
query, a sort and a packed scan with two separate reductions per event.

## A controlled reversal

A store starts with 11 units and holds 20. Deliveries take the level to 18
and sales leave a varying level between 4 and 16. Each delivery is 18 minus
the preceding target level. Each sale is 18 minus the next target level.
Neither limit clips the actual trajectory. Starting one unit higher also
survives at every step, since the pre-sale level would be 19. Consequently
even the final 64 events cannot determine the answer on their own.

The audit requests the last position, an empty group and every position
from zero through the last. It then reverses the three groups. The first
order forces fallback. The second resolves each event in one step and
answers the repeated endpoint immediately. Both must return exactly the
same groups in their respective orders.

## A limit of the packed scan

The virtual inventory starts at 112. Write p for a virtual post-sale value,
f for the corresponding pre-sale value and z for the actual level minus
the virtual level at block entry. The first certification test requires

    0 <= p + z <= capacity − 31

The right endpoint is negative for this store, so no byte passes. Even
replacing 31 with the observed maximum sale is too conservative for the
whole block. The highest inventory and the largest sale occur at different
events. Their sum exceeds capacity although the paired values sum to 18.

All virtual levels are valid and every query gap in the sorted pass has
length one. The code evaluates a minimum and a maximum on separate slices
for each gap. The audit checks the fallback decision, the complete packed
coverage and every table entry. These counts follow from that control flow.

| Events | Requested positions | Gap reductions | Proposed block reductions | Elements examined by either set of reductions |
| ---: | ---: | ---: | ---: | ---: |
| 256 | 258 | 512 | 2 | 512 |
| 4096 | 4098 | 8192 | 2 | 8192 |
| 16384 | 16386 | 32768 | 2 | 32768 |

## One certificate for a dense block

After verifying the virtual bytes, try the following condition on the
remaining block when many requests fall inside it.

    min(post) + z >= 0  and  max(filled) + z <= capacity

Every delivery then leaves the same offset because the pre-sale level
fits. Every sale leaves the same offset because its result is nonnegative.
Induction gives the actual value p + z at every requested position. Either
equality is safe. If the condition fails, retain the existing per-gap logic
to handle real clipping. After a partial clean prefix the extrema must
cover only the still unresolved, verified part with its current offset.
For normalized flows use the reduced capacity and corresponding arrays.

The audit implements this guard and reconstructs its inputs independently
for checking. A production implementation could reuse the two byte arrays
already available in the packed scan. The test includes an exact boundary
touch and two single-event changes that violate opposite limits. The guard
rejects each violation, where keeping the old offset would give a wrong
answer at that event.

The certificate eliminates repeated slice expressions and reduction calls
on the successful examples. Both methods still examine two entries per
event in the extrema calculation. Discovery, packing, indexing and output
remain real costs. Failure can add two scans, so sparse requests and frequent
clipping favor skipping this extra check. A dense forward sweep can also
avoid the packed setup entirely. There is no timing comparison here.

The same argument applies to a capped buffer with arrivals before departures.
A common offset survives if every intermediate level remains within bounds.
Checking just the final levels could miss an earlier overflow.

## Reproduction

Run `python3 -B audit.py trial.py improved.py` with the original and
proposed modules as arguments. The independent reference replays the
recording and indexes its states in the requested order. The checks compare
all values, nested types, repeated positions and retained replies. Small
stock tests enumerate every three-event history with both flows from zero
through two, every capacity from zero through three and every legal initial
level. Other cases cover persistent smoothing carries, every viewport
height, empty requests, very large capacities, common shifts in flows,
packed block boundaries and virtual excursions in both directions.
