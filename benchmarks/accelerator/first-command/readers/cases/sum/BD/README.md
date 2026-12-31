# Reading long decimal fields

The valid documents start with empty tables, signed limits and negative zero in every column. A spaced export uses escaped names and mixed JSON whitespace. A compact grid fills all 16,384 blue rows with ordered coordinate pairs.

Three corrupt exports change individual fields. A huge integer ends in 42, which a fixed-width accumulator might retain after losing the high digits. Thousands of zeroes after a minus sign break the leading-zero rule. A decimal point followed by zeroes makes 17 invalid as a plain integer. The last document loses a closing bracket immediately after the final grid row.

The checker compares decoded tables with independent lists. Numeric hooks preserve long tokens so integer conversion limits and floating-point rounding cannot obscure the rejection reason.
