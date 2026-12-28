# Parcel status at a sorting bank

A warehouse display shows the most recent package status for each of four
chutes. Every history covers a separate bank. The output is one packed status
per history in input order. There is no package identifier or event timestamp.

## Reports and state

Each chute has room for one assignment. Its two bits encode 0 for vacant,
1 for an assigned parcel on its way, 2 for a parcel awaiting pickup and 3 for
a parcel needing manual sorting. Chute zero occupies the least significant
pair of bits. The four pairs give 256 possible states.

An event numbered `4 * chute + status` replaces just that chute's status.
Reports are authoritative even after a missed scan, so a transition can
skip intermediate steps. Event 16 reports that the whole bank has been
cleared. It takes any state to zero. For example, starting from 255, the
reports 6, 16, 13, 2, 12 leave only chute zero awaiting pickup. The answer
is 2. An empty history preserves its initial state.

## Generated input

`cases(seed)` returns one transition table and 120 short histories of 280
to 399 reports each. Each bank starts partway through a shift. One chute
receives more traffic, some scans repeat the current status and an assigned
parcel occasionally needs manual sorting. A bank clear has probability
about one in 240 per report. The data is synthetic.

## Manual implementation

`special` works backwards from the display. It records a bit the first time
it finds a report that writes that bit. Older reports cannot change it.
When all bits are settled, the rest of the history can be skipped. Bits
still unresolved at the start come from the initial state.

The function builds its masks inside each call. For this table every bit
is either a constant or a copy of the same input bit. The row's value on
state zero gives the constant ones. Its values on zero and 255 differ
exactly at the copied bits. This reasoning requires independent assignments.
It would fail for counters or operations that toggle bits.

A quiet chute can force a scan of the entire history if the bank was never
cleared. The method answers only the final status. It cannot reconstruct
earlier movements or count parcels.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
chronological table replay, a model with four separate status values and
the manual method on seeds 1 and 2 and on boundary cases.
