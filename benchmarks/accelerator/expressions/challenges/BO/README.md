A chain can pass every adjacent comparison separately and still have no
complete path. In deadend, removing either endpoint restores a match.
Counting partial paths creates a spurious group.

Stairs mixes strict and inclusive comparisons at repeated keys. Pivot
gives two rows the same incoming key but different outgoing thresholds.
Combining those rows before testing their descendants loses information.
Zigzag reuses a threshold in a square, so independently summing its
factors breaks the correlation.

Bounds reaches both signed endpoints and exceeds 64 bits. Balance retains
positive counts when signed contributions cancel. Holes excludes both
tied rows and all their completions. Ladder alternates comparison
directions across eight tables. Deduplicating its first four tables
without tracking multiplicity divides both answers by sixteen.
