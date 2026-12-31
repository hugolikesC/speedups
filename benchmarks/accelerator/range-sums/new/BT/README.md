# Coverage for two passes over label proofs

A print shop prepares one proof sheet for each layout in a catalogue.
The first pass floods the rectangle from the first label edge to the last,
including the gaps between labels. The second pass applies a rectangular
spot of varnish to every label in a chosen set of leading columns.

The first two indices count additional columns and rows after the first.
A sheet with four columns has four variants, varnishing one through four
columns. Each variant needs a fresh background. The third index counts
varnished columns after the first.

The result is total coverage in square millimetres across both passes.
A varnished patch counts once per pass. The model assumes equal horizontal
and vertical gaps. It excludes sheet margins, registration marks and spoilage.
It does not estimate liquid volume.
