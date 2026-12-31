# Overlapping matches with shared endings

A word and its suffixes can match at the same ending position.
Their starting positions differ, so clipping a window can remove one match
while preserving another. In `abababa`, the word `ababa` starts at 0 and 2.
The shorter `aba` starts at 0, 2 and 4. Moving the left boundary to 1
leaves one long match and two short ones.

The twelve cases include a broken repetition, all byte values and words
up to 64 bytes long. Three large texts exercise a chain of repeated
bytes, distinct records sharing a 63-byte tail and four phases of a
periodic signal. The checks try every legal start for selected requests
and verify how trimming each edge affects the count.
