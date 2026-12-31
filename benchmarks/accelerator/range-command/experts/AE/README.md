# Scoring every leftward slide

For a row of width w, entering column j allows j + 1 destinations. Starting positions contribute multipliers from one to w − j − 1. Their sum is the binomial coefficient C(w − j, 2). Summing by column gives base times C(w + 2, 4) plus twice rise times C(w + 2, 5).

The board total is n(n² − 1) times a cubic divided by 90. The cubic is 3 base (4n² + 5n − 1) + rise n (8n² − 17). The total starts at zero and its forward difference gives the next odd row.

Through 700 rows the numerator fits a signed word of 64 bits. With n at most 10¹², base at most 12 and rise at most 6, the two nonnegative factors stay below 10³⁶ and 4.81 × 10³⁷. Four 64-bit words therefore suffice for exact multiplication and division. Work is constant within these limits.
