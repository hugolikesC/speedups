# Home points in a seven-a-side penalty league

Each side takes seven kicks in a league fixture. The standings board
shows three points for a home win, one for a draw and zero for a loss.
It displays the current result even while a score is under review.

A nonnegative integer up to `10**12` holds the fixture number above its
low byte. The upper four bits of that byte describe the home side and
the lower four describe the visitors. Each side has a review flag in
its high bit and the goal count in its other three bits. For example,
`0x03B3` records a 3-3 draw with the home score under review. The board
shows one home point.

`unique(seed, n)` assigns fixture numbers from `seed` through
`seed + n - 1`. They stay below `2**31` over the requested range, so
the complete records stay below `2**39`. Distinct fixture numbers make
the records unique regardless of repeated scores. Each block of 16
fixtures visits every home field once because the step is five modulo
16. Each new block advances the away field for that home field by one.
Together, 16 blocks cover all 256 low bytes.

## Batch calculation

`convert` extracts and compares the two goal counts. For a batch of
at least 16 records, `fast` first handles an exact repeat of a single
record with one conversion. Otherwise it masks each record with `0x77`
and collects the remaining score bytes. With home count h and away
count a, the byte equals `16*h + a = 17*h + (a - h)`.

The difference is between -7 and 7. Modulo 17 a draw has residue zero,
a home loss has residue 1 through 7, and a home win has residue 10
through 16. Residues 8 and 9 are unreachable. This makes a 17-byte
period sufficient. Fifteen copies and one final draw entry give the
256 bytes required by `bytes.translate`. Translating and unpacking
preserves the order and multiplicity of every fixture.

Each call pays for its own table and temporary byte strings. Short
batches use the scalar map directly. The cutoff is a heuristic. Setup
and copying can outweigh the benefit of bulk translation, and a batch
with just a few distinct records may favor ordinary memoization.

Run `python3 -B -bb check.py` for hand results, exhaustive low-byte
coverage, mixed seeds, duplicate records and 8192-item permutations.
