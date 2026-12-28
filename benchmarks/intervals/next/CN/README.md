# Reusing interval endpoints across short queries

Consider all combinations of 16 start positions and 16 end positions around
one cut. There are 256 different intervals but only 32 pieces between their
endpoints and the cut. For a stateless associative scan, joining exactly two
of those pieces gives each answer. This works even when order matters and
overlapping a single item would change the answer.

## Finding and filling a cut

`candidate.make` implements the trusted interval interface. It assumes valid
inputs, immutable data, pure callbacks, the ordered split law and a two-sided
identity. It does not use the optional fallback class.

For a nonempty interval, the highest differing bit of the start and the
last included index identifies the smallest aligned power-of-two region
containing both. Its midpoint separates them. At a given bit level either
endpoint alone determines the region. A lazy disjoint sparse table can
therefore use the start as the left key and the negated exclusive stop as
the right key. The midpoint itself cannot be a positive left key at this
level. Its entry records that the first request at this cut ran directly.

On later misses the evaluator saves summaries from each endpoint to that
cut. For a stateful scan each key also includes the incoming state of that
piece. The left answer supplies the right input state. Different starts
can thus share a right piece if they reach it in the same state.

For one state, a missing long piece grows from the nearest cached aligned
boundary toward the requested endpoint. A shared pool supplies fixed-size
cells. A cell added on the left is prepended, one on the right is appended.
The final partial cell is scanned at its absolute offset. Pieces up to two
cells long are scanned directly on a miss.

## Costs and storage

Intervals up to 12 items scan directly. Other partial ranges consult a
1,024-entry exact cache. Cut indexing starts at three cells. A cell spans
a power of two of at least 16 items, chosen from the width hint and array
length to keep at most 2,048 full cells. A cold fill spanning B cells can
need O(B) lookups, scans and joins. Two cached sides need one join and an
expected constant number of lookups. Each level resets at a size threshold
and can grow by one fill past it. Releasing cached objects costs work too.

Any nonempty edit batch retires the range tables, even for unchanged values.
Repeated stateless whole-array requests have a separate balanced reduction.
Sparse edits refresh dirty leaves and their ancestors on demand. Touching
half the blocks or more leads to a fresh scan. The first edit copies the
backing tuple to a list. Duplicate positions are applied in order.

For repetition, each visited state has a vector of powers of one fixed item
at its original offset. The next power composes the last one with the same
power from its outgoing state. For S states and count C, a cold request
needs at most S singleton scans and O(S log(C+1)) entries and joins. A warm
request uses O(log(C+1)) entries. At most 128 item positions are retained.
Edits remove powers for the affected positions. All bounds count summaries.
Large contributions can make storage or joins impractical.

## Reproducible callback counts

Run `python3 -B check.py path/to/interval.py` with Python 3.10 or later.
Each row includes 256 requests from a fresh engine with default width.
The triples count scan calls, input positions handed to scans and joins.

| Requests | Original | Candidate |
|---|---:|---:|
| All combinations of 16 starts and 16 stops | 256 / 36864 / 0 | 40 / 528 / 292 |
| Same intervals counting drops with five states | 256 / 36864 / 0 | 97 / 7088 / 255 |
| Eight recurring 24-item intervals | 256 / 6144 / 0 | 8 / 192 / 0 |
| Disjoint 48-item intervals | 256 / 12288 / 0 | 256 / 12288 / 0 |
| Two short intervals at each new cut | 256 / 12544 / 0 | 384 / 12544 / 128 |

The last case pays for both pieces without a later use. Even matching
callback counts omit indexing, slicing, allocation and cleanup. Cheap
scanners, expensive joins or frequent edits can favor direct evaluation.
