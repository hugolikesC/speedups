# Counting zero bytes in mostly unrelated buffers

`cases(seed)["binary-zero-count"]` returns `(scan, merge, documents)`. The
answer is the number of individual zero bytes anywhere in a binary buffer.
For example, `scan(b"\x00A\x00\x00")` is 3. Each byte belongs to exactly one
side of a split, so `merge` adds the two counts. Empty input contributes 0.

The 64 snapshots start with a fresh buffer. Of the 63 transitions, 60
replace the entire buffer with fresh random bytes. Every group of four
snapshots draws a base length from 16,384 through 20,479 bytes. This gives
many same-length replacements. At zero-based indices 11 and 51, one byte
of the previous snapshot changes from zero to one or from nonzero to zero.
At index 31, a zero byte is inserted. Each small edit changes the answer.

A local `random.Random(seed)` supplies lengths, edit positions and bytes.
Each payload draw takes the top 48 bits of the fractional `random()` result
and emits six bytes in little-endian order, discarding any excess at the end
of a buffer. Generation takes linear time and stores all snapshots for replay.

This case offers little repeated content to reuse and a cheap whole-buffer
scan. `special(scan, merge)` uses the known zero-count operation directly
and ignores both callbacks. Its `apply(data)` calls `bytes.count` in linear
time with constant auxiliary space and retains no history. It rescans even
after a single-byte edit and only implements this summary.

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
