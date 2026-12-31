# Overlapping byte matches at window edges

A search across a whole buffer can count a match that starts inside a requested window but ends outside it. For a word of length k, the last valid start is the exclusive right endpoint minus k. A shorter window cannot contain the word.

In hexadecimal, FF 00 FF occurs twice in FF 00 FF 00 FF. The matches share the middle byte. Trimming either end leaves one match. Trimming both leaves none.

Paired requests move one boundary by one byte to admit or exclude a single possible start. The cases cover all 256 byte values and word lengths from 1 through 64. Two large batches test alternating bytes and 60 words that differ only in their final byte.
