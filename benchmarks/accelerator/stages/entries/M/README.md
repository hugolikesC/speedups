# Shelf names for individually numbered label rolls

A print shop scans each roll into inventory. The catalog describes a product shared by many rolls. Every scan needs a shelf name in its original position, even when two names are identical.

A ticket has 15 decimal digits. Its five fields have fixed widths.

| Field | Digits | Example |
|---|---|---|
| Stock | 1 | 3 for Kraft |
| Label width in millimetres | 3 | 038 |
| Label height in millimetres | 3 | 025 |
| Labels on the roll | 4 | 1000 |
| Individual serial | 4 | 0042 |

The stock codes 1 through 4 mean Matte, Gloss, Kraft and Clear. Dimensions and quantities are positive. The liner includes a 2 mm gap after every label, including the last. There is no extra leader or trailer.

For ticket §303802510000042§, §prepare§ removes the serial to produce catalog code §"30380251000"§. The liner uses 1,000 pitches of 27 mm each. Parsing the catalog code and formatting the length to the millimetre gives §"Kraft 38 x 25 mm - 1,000 labels - 27.000 m"§.

## Sharing work within one batch

Equal catalog codes always give equal names, so a repeated code can skip parsing and formatting. The batch implementation goes further. It divides the numeric product code by ten million. The quotient contains stock and width. The remainder contains height and quantity, which together determine the entire length calculation. Fixed field widths make these divisions equivalent to slicing the decimal text, even for fields with leading zeroes.

Three local dictionaries store full names, stock and width prefixes, and height and quantity suffixes. A new product can reuse either part independently. Even if all 8,192 products differ, the generated catalog has at most 256 possible prefixes and 512 suffixes. The implementation also handles other dimensions and counts that fit the ticket format.

Work is expected linear in the number of tickets under ordinary dictionary hashing. Storage beyond the output grows with distinct products and distinct parts. Small orders or products sharing few parts may spend more on lookups and extra strings than they save. All tables start empty on each call.

## Reproducible inputs

The generator maps each residue §i % k§ to a 17-bit variant. The odd step is coprime to the modulus, so distinct residues produce different variants. Four disjoint bit fields select the stock, width, height and count. Each selection is one-to-one, giving exactly k distinct product codes. The low 17 bits of the zero-based seed change the starting variant. The remaining seed bits set the first serial. Serials advance modulo 10,000, so even a batch of 8,192 rolls of one product has distinct tickets.

Run §python3 -B -bb check.py§ for hand examples, an independent decimal rendering, the residue property, mixed and reordered tickets, repeated inputs and empty batches.
