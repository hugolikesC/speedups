# Total travel for curved engraving patterns

The odd stroke counts in a column sum to n². Across the columns, the base stroke and lift contribute 2n³ times their combined length. The column increment contributes n³(n−1) times the growth setting.

Each positive offset k occurs in n−k rows on each side. Their squared offsets sum to n²(n²−1)/6 per column. Including the return stroke and multiplying by n columns gives n³(n²−1)/3 times the curve setting. All distances are in micrometres.

Putting all terms over three leaves a numerator that fits 64 bits through 4096 rows. For larger plates the solver cancels a factor of three from n−1, n or n+1 before multiplying. The factor multiplying n³ fits 83 bits. Each n adds at most 40 bits under the trillion-row limit. A fixed number of full-width products therefore suffices for the 203-bit bound. The solver returns fresh big integer storage. Larger limits require new bounds.
