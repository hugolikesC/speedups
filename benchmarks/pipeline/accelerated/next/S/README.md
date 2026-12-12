# Puzzle progress as compact JSON

Run `python3 -B check.py` with Python 3.10 or newer. Each entry in `stream.cases(seed)` contains a tuple of labels, a list of complete value tuples and a writer factory. Instantiate `writer = factory(names)` and call `writer.encode(values)` once per snapshot. Each reply is immutable ASCII JSON with a final LF. Both writers sort labels by their original strings before escaping them.

## Prefix flips

A stack contains 60 disks with distinct diameters 10 through 69. Position `p00` is the top. A move reverses a prefix. To place the largest remaining disk, bring it to the top if needed, then reverse the unsorted prefix. The initial two shuffled parity groups have at most one pair of neighbors with consecutive diameters. A reversal changes at most one such adjacency, so at least 58 flips are needed. The algorithm uses at most 117.

The writer accepts up to 64 labels and plain integers from 10 through 99. Escaping every label to ASCII leaves 128 byte values free. The constructor puts two high-byte markers per position into a template, one for tens and one for units. Their indices follow the input order even when the labels are unsorted. Each call converts the values to bytes, translates the two digit columns and uses them to translate the template in one pass. Punctuation and escaped labels stay unchanged. Every frame of this puzzle takes 662 bytes.

## Sixteen-symbol grid

Each of 16 labeled rows is a 16-character string. A dot marks a hole. The symbols `0123456789ABCDEF` must each occur once per row, column and four-by-four box. Snapshots follow individual fills, inspections, undos and redos.

For zero-based row `r` and column `c`, the starting solution uses symbol index `(4*r + r//4 + c) % 16`. Remove cells with `r % 4 == c % 4`. Each row then lacks four symbols in one residue class modulo four. In each box the four missing indices have distinct residues. Their intersection forces the value at each hole. Shuffling symbols, bands, stacks and rows or columns within their groups preserves this property.

The writer trusts the puzzle's restricted row alphabet. It inserts whole rows between fixed escaped label fragments, joins them and encodes once. An equal value tuple reuses the previous immutable reply. Every frame takes 418 bytes. **Use validated board rows only.** Arbitrary strings containing quotes, backslashes or controls would require JSON escaping.

## Checks

The checker validates legal moves and the solved endpoints independently. It compares every response with a direct JSON dump and replays in reverse order with reversed label order. Boundary checks include escaped Unicode labels, all 90 allowed diameters at every marker pair and every permitted character at every grid position.

| Seed | Puzzle | Labels | Frames | Changed fields | Repeated replies | Total bytes |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Stack | 60 | 112 | 2,506 | 0 | 74,144 |
| 2 | Stack | 60 | 108 | 2,370 | 0 | 71,496 |
| 1 and 2, each | Grid | 16 | 97 | 80 | 16 | 40,546 |

Changes and repetitions compare consecutive snapshots. Byte totals include every reply. No timing measurements were taken.
