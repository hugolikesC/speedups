# Conveyor bin packing previews

A packing station has seven stacking bins. A controller previews where each waiting bundle would go if admitted next. Every preview uses the reported clearances independently. No preview consumes space. The output is a routing command for every queue position in order, including duplicates.

## Input and decision

One little-endian word holds eight bytes. The low byte holds bundle height in centimetres from 1 through 127. The next seven hold the remaining spaces in bins 1 through 7, each from 0 through 127. Zero space makes a bin unavailable. This is a PLAIN pipeline. Every sensor change appears in the next frame's words, with empty field and change tuples.

Of the bins that fit, choose the one with least space left after placement. The lowest bin number wins ties. The score is eight times the remaining space plus the chosen bin number. A score of −1 means no fit. The second stage maps that to command 0 for recirculation. For a fit, the command gives the bin number and adds 8 to request an exchange after placement if less than 8 cm will remain. That threshold reserves enough room for the smallest standard bundle.

For a 16 cm bundle and clearances of 40, 24, 24, 15, 0, 7 and 50 cm, bins 2 and 3 tie. Bin 2 wins with score 66 and command 2. Reducing its clearance to 23 cm changes the command to 10. Reducing it to 15 cm sends the bundle to bin 3 with command 3.

## Streams

Both streams cover 32 frames of 16 stations. The ordinary stream polls queues of 12 standard bundles. Clearances and heights come in 8 cm steps, so several bins often offer the same fit. Between polls one or two stations advance their queues and update one clearance each. A reported full bin can be exchanged for an empty one. Sensor readings are inputs independent of the preview results.

The adverse stream reviews separate waves of custom orders. Each station reports new clearances and 8 to 14 bundles per wave. Centimetre resolution and the new snapshots leave fewer identical words to reuse.

## Specialist and transfer

The specialist repeats the height across seven bytes. XOR with the clearance bytes gives differences in the range 0 through 127. Subtracting each from 128 leaves the high bit set exactly for equal inputs. No byte borrows from its neighbour. The least set high bit identifies the first exact fit, which always requests an exchange.

Otherwise the specialist sets each clearance's high bit before subtracting the repeated height. Each byte now holds 128 plus the signed slack, between 1 and 254. Toggling the high bits restores nonnegative slack and puts undersized bins above 127. A byte minimum and its first index recover the winning slack and bin. A minimum above 127 means every bin is too small. The seven-bit input bounds are essential to both subtractions.

A general runtime can cache the final result of a pure, field-free pipeline by the full input value. This skips both stages on a hit even if the item moved. Equal consecutive item tuples can share an immutable answer. Calculations that read changing fields also need evidence that those reads still hold.

Here the cache starts empty for each job. After at least two computed frames and 256 mapped positions, the specialist drops it if fewer than one in six lookups hit. This one-time heuristic can miss later reuse or retain many distinct keys if the mix changes. It affects only work and storage. Tuple equality can scan an entire frame, and every computed frame still needs an ordered output tuple. The packed arithmetic is specific to the record layout.

## Checks

`check.py` checks the two visible seeds, compares complete answers to fresh scalar evaluation and checks each decision independently by taking the minimum feasible pair of clearance and bin number. It also covers hand-calculated examples, repeated frames, reordered positions and every height and clearance pair with six other bins closed.
