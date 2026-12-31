# Heading and line differences across folders

Each ordered pair in different folders contributes its heading difference times its line difference. Exchanging tables reverses both signs. We index the smaller table by folder, using an array for compact labels and a map otherwise.

Subtract a folder's statistics from the overall totals to obtain count N, heading sum H, line sum L and sum P of within-row products. A row with h headings and l lines contributes `P + N*h*l - H*l - L*h`. Duplicates count separately.

When both inputs agree row by row on these three fields, compare each row with its predecessors and double the result. Document IDs never affect the sum. Expected time is linear in both lengths combined. Space is linear in the shorter length.

Each expanded term has magnitude at most 16,384 × 10¹². Each pair contributes at most 4 × 10¹² in magnitude. Blocks cover at most 2,305,843 pairs, keeping even partial sums within signed 64 bits. Block totals and doubling use `big.Int`.
