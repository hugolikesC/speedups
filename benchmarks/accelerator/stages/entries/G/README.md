# Preview space reserved for staged files

A file transfer queue reserves space in blocks of 256 KiB. Its scheduler expects each reservation as a decimal count of KiB in an ASCII byte field. The queue shows the same reservation in MiB with two decimal places. One KiB is 1024 bytes and one MiB is 1024 KiB. Files are allocated separately, with no space reserved for an empty file.

For example, a file of 1,500,000 bytes needs six blocks. The scheduler receives `b"1536"` and the preview reads `1.50 MiB`. Any size from 1,310,721 through 1,572,864 bytes has the same field and preview.

## Two ways to build the preview

`prepare` rounds the byte count up to whole blocks and encodes the KiB field. `finish` reads that field and converts it to MiB. Every valid field represents a multiple of a quarter MiB. Even at the maximum input of `10**15` bytes, the block count fits in an unsigned 32-bit integer. Binary64 arithmetic represents each of these quarter MiB values exactly.

When only the preview is needed, `fast` skips the wire format. It uses the block count as a dictionary key because multiplying by 256 and writing decimal digits preserves distinct counts. Each distinct reservation gets one label per request. The low two bits of the block count select the number of quarters after the decimal point. The remaining bits give the whole MiB. The function builds each of the four possible suffixes only when needed and appends labels in input order.

Many distinct files can share a reservation, allowing the preview to reuse the same string. Even when all reservations differ, the preview avoids the intermediate bytes and decimal parsing. The dictionary takes space proportional to the number of distinct reservations. Setup and lookups can outweigh the saved work on small or mostly distinct requests. This shortcut assumes a fixed allocation unit and cannot supply the scheduler field when that field is also required.

## Reproduction

`make(seed, n, k)` walks through allocation intervals using an odd stride modulo 65,536 and a separate odd stride modulo 262,144 for byte positions within intervals. Each walk visits every residue before repeating. Indexing the first walk by the position modulo `k` produces exactly `k` reservations. Indexing the second by the full position makes all file sizes distinct for up to 8192 inputs.

Run `python3 -B -bb check.py` to check hand-worked examples, integer arithmetic, exact types, generation, permutations and mixed batches.
