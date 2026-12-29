# Centering product titles on roll labels

A print queue contains one record per roll of tape. The printer needs the
left edge of the product title in dots. Its printable line is 480 dots wide
and its fixed font advances 12 dots per character.

Each record starts with `U`, a 13-digit unit serial and one space. The rest
is the title, from 1 to 40 printable ASCII characters. Every space in the
title takes a cell. The serial identifies a physical unit, so several
distinct records can carry the same title.

For example, `U1234567890123 Red vinyl tape 12mm x 5m` carries a 24-byte
title. It fills 288 dots. Centering it leaves 96 dots on each side, so the
answer is the integer 96.

## Two ways to lay out a batch

`prepare` extracts the title as the ASCII bytes sent to the printer.
`finish` subtracts the printed width from 480 and halves the remaining
space. Equal titles can share this calculation, though finding those
matches can cost more than the arithmetic.

`fast` uses the record format directly. A record of length L has exactly
L minus 15 printed bytes, so the left edge is 330 minus 6 times L. Each
nonempty call builds a 56-entry tuple indexed by complete record length.
Two built-in maps take lengths and look up positions in the original order.
This skips slicing and encoding even when every title differs. Table
construction can dominate small batches. A variable header, multibyte
encoding or proportional font would require a different width calculation.

## Synthetic orders and checks

Eight colors, eight tape kinds, sixteen widths and eight lengths give
8192 distinct titles. An odd step modulo 8192 visits every combination
once. The generator cycles through the first k titles of that sequence,
starting at a seed-dependent position. Unit serials advance independently.
Even the last serial in the largest allowed batch fits in 13 digits.

Run `python3 -B -bb check.py` for hand examples, all printable title
widths, equal-margin checks, catalog coverage, uneven cycles, permutations,
mixed orders, duplicates and the empty queue.
