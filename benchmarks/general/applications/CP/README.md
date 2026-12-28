# Checking spacing and glyphs in a catalog proof

A production editor tracks characters that can change where a line wraps
and checks for the replacement character before releasing a catalog.
Each preview supplies the complete source as bytes. No edit locations
or record boundaries are available.

The session opens an empty proof, imports a draft and revises individual
listings. House style changes affect the whole catalog. An inserted
supplier section then receives local edits before moving to the end.
Removing discontinued listings, changing line endings and reopening
the export exercise further transitions between activities.

## Report

`scan(data)` returns the byte length, a tuple of six counts, the first
two bytes and the last two bytes. Short inputs retain as many bytes as
available at either end. The counts use these UTF-8 spellings in order.

| Code point | Character |
| --- | --- |
| U+00A0 | Nonbreaking space |
| U+00AD | Soft hyphen |
| U+202F | Narrow nonbreaking space |
| U+200B | Zero-width space |
| U+2060 | Word joiner |
| U+FFFD | Replacement character |

The report counts literal sequences even in arbitrary binary data. A
malformed byte does not itself count as a replacement character. The
report cannot determine which characters were intentional or predict
the final line breaks of a specific font.

## Combining reports

Each spelling starts with a lead byte followed by one or two continuation
bytes. Two occurrences cannot overlap. To count matches crossing a join,
`merge` checks the last and first byte for two-byte spellings and up to
two bytes on each side for three-byte spellings. Neither side alone can
hold the full spelling in that check. For example, ending a chunk with
hex E2 80 and starting the next with 8B adds one zero-width space.

The outer bytes are reconstructed from the two heads and two tails.
This gives exactly the report for concatenation, so parenthesization
does not affect the result. The empty report acts as the identity.

## Manual implementation

`special().apply(data)` retains one preceding input and its report.
An equal input reuses the immutable result. Otherwise, for sufficiently
large proofs it compares disjoint blocks from the two ends, halving the
block size down to 256 bytes. Matching the ends independently allows
insertions and deletions.

The editor subtracts counts from the old middle and adds counts from
the new middle. Both windows include up to two extra bytes on each side.
Any occurrence omitted from these windows lies wholly in an unchanged
end and has an identical counterpart. The method uses full counting for
short inputs or when the two windows together would cover at least as
many bytes as the new proof.

Comparison and temporary slices can still cost linear work and space.
The method retains the last proof while its instance is live. Edits at
both ends can require counting the entire new proof.

Run `python3 -B check.py` from this directory on Python 3.10 or later.
The checks use an independent decoding oracle, arbitrary binary splits,
both merge orders, interleaved sessions and retained replies.
