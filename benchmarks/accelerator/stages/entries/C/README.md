# Imperial labels for metric banner orders

A print shop records each cut in whole millimetres and prints a feet-and-inches label for the finished roll. The label rounds to the nearest sixteenth of an inch. The original measurement stays on the order.

Each ASCII byte record starts with four decimal digits followed by `mm|order-` and a fourteen-digit order number. `prepare` extracts the millimetres as an integer. `finish` produces a string with whole feet, inches and a reduced fraction where needed. For example, `2500mm|order-00000000000098` gives `2500` and then `8 ft 2 7/16 in`.

## Exact conversion

One inch is 25.4 mm, so a millimetre is 80/127 of a sixteenth-inch unit. Multiplying the length by 80, adding 63 and dividing by 127 with integer floor gives the nearest unit. The odd denominator rules out an exact halfway case. Rounding before splitting into feet and inches handles a carry across a foot boundary. For example, 304 mm displays as `0 ft 11 15/16 in` and 305 mm as `1 ft 0 in`.

## Shared work within a batch

Different orders can request the same size. `fast` looks up the four-digit field before parsing it, so it can reuse a complete label even when every order number differs. On a miss it splits the rounded quantity into whole feet and a remainder from 0 through 191. A four-digit length can have at most 32 whole feet. Two local lists hold the 33 possible prefixes and 192 possible inch descriptions, formatting each only when needed.

Even distinct sizes can share parts. At 4,024 mm the roll is exactly five feet longer than at 2,500 mm. Both labels end in `2 7/16 in`. A new order always appends one result in input order. The tables start empty on each call. The dictionary grows with distinct lengths, and the output grows with orders. For a short batch with little overlap, allocating the lists, hashing fields and storing strings can outweigh the formatting saved.

## Generating and checking records

`make(seed, n, k)` gives each position a distinct order number. Lengths range from 500 through 9,499 mm. The generator advances by 197 modulo 9,000 for each successive residue of the position modulo k, starting at a seed-dependent offset. Since 197 and 9,000 are coprime, all k residues yield different lengths up to the supported limit of 8,192. The empty case returns an empty tuple.

Run `python3 -B -bb check.py` with Python 3.10 or later. The checks compare the entire four-digit field range to exact rational arithmetic and exercise the generator, reordered records, mixed seeds and duplicates.
