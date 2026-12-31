# Overlapping matches at window edges

A batch can reuse the positions of each word across many searches. Counting starts inside a window can include matches that end outside it. For a word of length w, the last legal start is the right endpoint minus w. A shorter window always gives zero.

The word aaa occurs three times in aaaaa, starting at offsets 0, 1 and 2. Trimming either end removes one occurrence. The larger cases repeat a single byte or cycle through three distinct bytes. Paired requests move one edge across a known match and must lose exactly one hit. Other cases interrupt a pattern with a unique byte, cross runs of different byte values or ask only about windows too short to match.
