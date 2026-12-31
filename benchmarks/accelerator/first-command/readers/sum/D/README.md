# Reading bounded integer tables

The scanner walks the original bytes and compares keys directly with the remaining expected names. Only a Unicode escape can encode an ASCII identifier character through a JSON escape. Decoding those bytes during comparison handles alternate spellings without allocating key strings. A non-nil empty table also marks its name as used.

A numeric table contains no quotes. Counting row openings before the next key sizes the result in advance. The count must fit both the 16,384-row limit and the available bytes at ten bytes per row including separators. This extra scan avoids growing and copying row buffers. Every field, separator and closing bracket still requires validation.

Compact single-digit rows use eight checked bytes after the opening bracket. The general path ends a number after a leading zero and rejects magnitudes above one million before another multiplication. The reader accepts only the fixed schema and rejects inputs over eight MiB.
