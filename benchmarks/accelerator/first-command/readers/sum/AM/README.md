# Reading four integers per row

The reader walks the original bytes and matches each key against the unused name slots. ASCII identifier characters can appear literally or as Unicode escapes. Both spellings select the same slot. An empty table receives a non-nil slice so a later duplicate still fails.

Before allocating a table, the reader counts row openings up to the next key or the end of the input. This works because a valid table contains no strings. Each row needs at least ten bytes including its following delimiter. The reader checks this bound and the 16,384-row limit before allocation, then validates every token independently.

After an optional minus, zero must end the number. Other magnitudes consume at most seven digits, safely below integer overflow. The range check rejects values above one million and the separator check rejects extra digits. This linear scan accepts only the specified schema within eight MiB.
