# Line capacity in a page layout

A print preview needs the number of complete text lines that fit in each page section. Each record identifies a document, page and section. Its last field gives the usable height after margins and padding, in hundredths of a point. A section uses a fixed ten-point line grid, including leading. Partial lines do not count.

For example, `D0000000035 P0007 S4 H=27843` describes a height of 278.43 points. The preparation step extracts the five ASCII bytes `27843` for the print engine. Each line consumes 1,000 units, so the section holds 27 lines with 8.43 points left over.

Distinct frames can have identical heights when a layout repeats. A cache keyed by the five bytes could share the integer conversion and division. Those operations are cheap, so hashing the field and maintaining a table may cost more than recomputing them.

The handwritten batch path uses the fixed field width. The first two digits of the height give the quotient directly and the remaining three encode the unused fraction of a line. It reads the two digits from each original string and converts them to an integer in input order. This skips byte encoding and division even for unique heights. The rule requires unsigned, zero-padded five-digit heights at the end of each record and exactly ten-point lines. A different line pitch or a different export format would require a new calculation. Setting up the slice and maps can outweigh the saved work on small batches.

The synthetic layout has four section identifiers per page. Its height sequence advances by 7,919 modulo 72,000 from a seed-dependent starting value. The stride shares no prime factor with 72,000, whose only prime factors are 2, 3 and 5. Consequently the first 8,192 entries are distinct. Repeating the first k entries gives exactly k prepared values while the page and section identifiers continue advancing.
