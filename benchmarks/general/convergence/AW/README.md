# Cricket over scoreboard

A scoreboard panel summarizes the legal deliveries in the over on display.
It updates from either an archived scoring feed or a short catch-up since
a saved snapshot. Each history is independent. The output tuple contains
one final panel ID per history, in input order.

## Display rules

The input scorer classifies each delivery into one of five byte codes.

| Code | Effect on this panel |
|---|---|
| 0 | Count a scoreless legal delivery without a wicket |
| 1 | Count a scoring legal delivery without a boundary or wicket |
| 2 | Count a legal boundary without a wicket |
| 3 | Count a wicket on a legal delivery, taking precedence over runs |
| 4 | Leave the panel unchanged for a wide or no-ball |

After six legal deliveries the completed over stays visible until the next
legal delivery starts a fresh tally. The panel excludes all non-counting
deliveries, even if they affect the match score. It tracks four counts,
so it cannot reconstruct run totals, delivery order or innings endings.

The 210 IDs enumerate the four counts by total deliveries from zero to
six. Within each total, list the sorted tuples of legal codes in
lexicographic order. The first IDs at each total are 0, 1, 5, 15, 35,
70 and 126. For example, starting at 70 means five dots. In the stream
`bytes((4, 1, 2, 3))`, the wide leaves the display alone, code 1 completes
the over, then a boundary and a wicket form the new tally, ID 13.

## Inputs and implementation

`cases(seed)` builds the same transition table for every seed. A local
generator shuffles 120 histories spanning 32 live updates of 0–8 legal
deliveries, 32 archived segments of 220–300 and 56 longer segments of
480–900. A delivery may have an extra non-counting event before it.
Most archives open with an empty panel. Live updates and some archives
start from sampled snapshots. The distributions are synthetic.

`special` takes the label, table and histories. It directly replays streams
of up to six bytes. For longer streams, a byte count gives the number of
legal deliveries. Adding the starting occupancy determines whether the
panel rolled over and how many legal deliveries to keep. A positive
multiple of six leaves six deliveries visible. With no legal delivery
the snapshot is unchanged.

The remaining counters commute within one over, so the implementation
can replay the required legal deliveries backward without copying a
suffix. This shortcut depends on the stated table and ID numbering.
A panel that preserves delivery order would require different logic.
Work is linear in histories plus event bytes, including the count and
any scan through trailing extras. Scratch space is constant per history.

Run `python3 -B check.py` here with Python 3.10 or later. It checks both
seeds against chronological replay, verifies every transition from an
independent counter model and covers empty inputs and rollover boundaries.
