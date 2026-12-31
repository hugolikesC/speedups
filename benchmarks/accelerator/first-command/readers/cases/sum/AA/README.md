# Whitespace around table data

A file can be compact, indented or assembled from differently formatted exports. The smallest example holds two empty tables. A short reversed example combines escaped key spelling, signed zero and duplicate rows. The compact export fills one table to its 16,384-row limit.

The striped file rotates spaces, tabs and both line endings around tokens. A key escape and a negative number cross 4 KiB boundaries. A long legal gap separates the last table from the closing brace.

Replacing the final newline with a vertical tab makes that same file invalid. Other failures cover a leading zero, a missing table bracket and a value below the minimum. The checks distinguish JSON syntax failures from integer bounds and verify each repaired document.
