# Counting rows before allocating tables

The first pass matches quoted keys directly against the expected ASCII identifiers. It decodes escapes while comparing and marks each matched name once, so alternate spellings cannot bypass the duplicate check. It locates row terminators, checks separators and records each table's byte range and row count. Every valid row contains at least seven bytes between brackets.

After checking the object boundary, the reader allocates one block for exactly the measured rows. Each table receives a slice in the requested order with capacity limited to its own rows. Empty tables remain non-nil. Retaining one slice can retain the whole block.

The second pass requires four signed decimal fields per row. Seven digits fit comfortably before the magnitude check. Extra digits and leading zeroes fail the delimiter check. Both passes take linear time. Malformed numeric fields can still trigger allocation, bounded by five tables of 16,384 rows.
