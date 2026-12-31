# Keeping each column with its source

A cached product needs the table index, column index and repetition count together. Sorting the table and column indices separately can turn different products into the same key. In the transpose case, each product uses all four tables and all four columns once. Their difference sums to 16,000,000,000,000,000,000.

Moving columns and tables together with their references preserves the layout total of −48. Swapping only the first table’s field references changes it to −232. Matching column distributions can also hide opposite correlations. Two positions containing the same table still represent independent row choices, even when rows repeat.
