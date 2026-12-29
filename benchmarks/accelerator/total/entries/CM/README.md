# Finding repeated keys with a sparse ruler

Each stage groups short sequences of up to sixteen keys directly. For longer sequences let s be the integer square root of the length. Mark the first s positions, every multiple of s and the last position, counting from zero. These marks form a sparse ruler. For any positive lag d below the length, the first multiple of s at or above d, capped at the last index, lies less than s beyond d. Its partner d steps back is in the prefix. Every such period produces a sampled match.

A match triggers exact cycle checks or dictionary grouping. Otherwise map directly. Restore positions in reverse stage order. A temporary tuple costs linear space but can expose shared inputs to expensive final work.

If 10,000 distinct records give distinct intermediate keys at the 200 marks and one new key everywhere else, all 9,800 copies get processed separately.
