# Do documents with equal heading counts have similar lengths?

For every pair with the same number of headings, square the difference in line counts and sum those squares. The result is in squared lines. Large gaps matter more, and common heading counts contribute more pairs. A zero can mean equal lengths or no matches.

Both inputs use the sections schema. Comparing a collection with itself counts both orders of each pair. A document paired with itself contributes zero. Repeated rows count separately regardless of document ID.

The reference groups the smaller input by heading count. Each group stores count n, line sum S and sum of squares Q. A matching length x contributes Q − 2xS + nx². For identical inputs the entire group contributes 2(nQ − S²).
