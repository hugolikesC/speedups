# Indexed front coding of byte records

[frontcode.py](frontcode.py) preserves byte strings, duplicate occurrences and input order. It uses the Python 3.10+ standard library. Encode text explicitly in the desired character encoding.

~~~python
from frontcode import Archive, encode

rows = [b'', b'\x00\xff', 'Björk'.encode('utf-8'), b'\x00\xff']
blob = encode(rows)
a = Archive(blob)
assert len(a) == 4 and a[-1] == rows[1] and list(a) == rows
assert a.length(-1) == 2
assert list(Archive(encode([]))) == []
assert list(Archive(encode(rows, reverse=True))) == rows
~~~

The encoder divides the input into consecutive blocks with at most 128 rows and 1 MiB of original bytes. A larger record occupies its own literal block. For more than 128 rows sharing their first 32 bytes, with each row at most 1 MiB, the encoder factors out the longest prefix of the lexicographic minimum and maximum. Every row shares this prefix because all strings starting with it form a contiguous lexicographic interval. Only the remaining suffixes enter the block encoder.

Within each block the encoder tries fixed-width literals or length-prefixed literals and, when it can improve the size, a sorted dictionary of distinct records. The first dictionary word is written in full. Each successor records how many initial bytes to retain from its predecessor and the remaining literal suffix. The original order is a vector of dictionary positions with one entry per input occurrence, omitted when the input already equals the dictionary. A constant block needs one word. The shorter representation is tried with zlib level 1 for payloads of at least 64 bytes. Compression is retained only for a strict reduction. These choices are heuristics. The encoder does not exhaustively compare compressed forms of losing candidates.

## When records share a suffix

Use `encode(rows, reverse=True)` to apply the same method to each record in reverse byte order. The input sequence keeps its order. A common suffix becomes a common prefix, and reversing each decoded word restores the input. All byte values are handled uniformly, including bytes inside multibyte text. Decode text after retrieving the original bytes. The encoder starts with a shortest row as the candidate suffix. Whenever a row lacks the current candidate, the candidate shrinks to their longest common suffix. This preserves the longest suffix shared by all rows considered so far. The encoder then reverses only the remaining parts, one block at a time. If any record exceeds 1 MiB, the whole archive falls back to ordinary `FCD1` so the encoder never needs an oversized reversed copy.

## Exactness and access cost

For distinct sorted words, a successor cannot be a prefix of its predecessor. It needs at least one new byte plus two lengths. Together with the count byte, first length, first word and any mandatory position vector, this gives the encoder's lower bound for skipping an unprofitable dictionary. In a chosen dictionary, restoring the recorded prefix of the previous word and appending the stored suffix reconstructs each word by induction. Selecting the stored positions then restores the input sequence including repeats. Literal and repeat blocks decode directly. Finally, prepending the common prefix in original block order recovers the input exactly.

Opening validates the checksum over the entire byte string and walks the block directory. This takes linear time in archive size. The archive retains the bytes, a cumulative record count per block, any common prefix, and one most recently decoded block. With an open archive, integer lookup uses binary search on block ends and reads at most one block. Uncompressed fixed-width lookups slice the original archive at a computed offset. Compressed fixed-width lookups share one inflated buffer. A cold dictionary lookup reconstructs the dictionary of that block. Access patterns alternating between blocks can repeatedly pay this cost. Iteration decodes each block in sequence. The `length(i)` method returns the original byte count. It reads directory metadata for raw fixed-width and repeated blocks, including oversized literals, so callers can check an output limit before copying a large record. Other modes may decode one bounded block. Negative indices follow Python list convention, and out-of-range indices raise `IndexError`.

## Binary layout and limits

All fixed-width integers are little endian. Counts fit unsigned 32 bits and payload offsets fit unsigned 64 bits.

* Every archive starts with four magic bytes and a 32-bit block count. `FCD1` proceeds directly to the directory. `FCP1` inserts 32-bit raw and stored prefix lengths and the stored prefix. Both lengths are positive and the stored length cannot exceed the raw length. A shorter representation is one zlib stream.
* `FCR1` and `FCS1` use the respective layouts of `FCD1` and `FCP1` on reversed words. Lookup restores the original byte order automatically. The CRC covers the actual magic bytes. Only `FCD1` permits an oversized literal.
* Each 13-byte directory entry stores the cumulative record count, cumulative stored payload size and one mode byte. The contiguous payload area follows. A trailing little-endian CRC32 covers everything before the checksum.
* Modes 0, 1, 2 and 3 mean fixed-width concatenation, length followed by literal for each row, front-coded dictionary, and a single repeated word. Adding 4 indicates an independent zlib stream. Lengths inside modes 1 and 2 use unsigned base-128 integers, least significant group first, with bit 7 marking continuation. They require one to three bytes and a shortest encoding.
* In mode 2 the first byte's low seven bits equal the dictionary size minus one. Its high bit signals a vector of one-byte positions immediately after that byte. Positions start at zero, stay in range and cover all distinct words. With no vector the dictionary size equals the block count of rows. The first word has a length and literal bytes. Later words have a prefix length, suffix length and suffix bytes. The decoder checks the prefix against the previous word and requires strict lexicographic increase.
* The decoder bounds inflation at 1 MiB plus 384 bytes for block metadata, or the declared prefix size for a common prefix. One extra byte detects overflow. It rejects unterminated streams and unused trailing compressed bytes. It also limits the total restored bytes of a block, including repeated references and the common prefix, to 1 MiB. The only exception is a physically present uncompressed singleton without a shared prefix.
* Header, checksum and directory failures raise `ValueError` at open. Content errors can raise the same exception when a block is read. The checksum helps detect accidental corruption. A recomputed checksum can describe a different valid archive. The bounds apply per block. Callers materializing the entire sequence must budget for its full decoded size.

## Measurements

The following generated examples each have 2,048 equal-width rows. The reference uses one zlib level 1 stream over all concatenated bytes with the width supplied externally for free. The indexed archive includes its complete header, directory and checksum. The repeated-prefix and repeated-suffix rows use the same 1,024 random bytes and 4-byte counter, with the order swapped.

| Test | Raw bytes | One zlib stream | Indexed bytes | zlib write ms | Indexed write ms | Indexed full read ms | zlib 32 reads ms | Indexed 32 reads ms | Indexed one read ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Text | 86,016 | 11,099 | 8,717 | 0.211 | 3.486 | 1.873 | 0.061 | 3.666 | 0.136 |
| Shared prefix | 2,105,344 | 16,693 | 4,009 | 3.324 | 1.369 | 0.580 | 0.573 | 0.164 | 0.016 |
| Shared suffix | 2,105,344 | 16,695 | 35,046 | 3.392 | 8.981 | 1.172 | 0.497 | 0.940 | 0.040 |
| Random | 262,144 | 262,230 | 262,364 | 5.597 | 4.947 | 0.323 | 0.051 | 0.059 | 0.021 |
| Identical | 4,194,304 | 18,312 | 257 | 6.245 | 0.580 | 0.133 | 0.980 | 0.105 | 0.014 |
| Short duplicates | 4,096 | 1,336 | 1,894 | 0.045 | 0.616 | 0.310 | 0.012 | 0.481 | 0.026 |

Times are medians of five process CPU measurements on a shared arm64 host with Python 3.15.3 and zlib 1.2.12. Each read starts from the compressed bytes. The indexed batch opens one archive and issues 32 lookups. The reference inflates once and slices 32 records. Previously decoded inputs are outside this comparison. Timings are sensitive to machine load and small absolute differences may be noise.

The binary prefix case used 76% fewer bytes than the single stream and took about 29% as much CPU for the batch. A shared suffix instead incurred repeated storage across blocks. The short text dictionary reduced size but repeatedly decoding dictionaries made sparse reads expensive. Short duplicate rows, random data and already materialized sequences provide little reason to use this index.

## Suffix experiment

A second comparison measured both orientations under the same timing convention. The common-suffix case now stores the 1,024-byte random suffix once. Reversing instead on a shared prefix loses that benefit. For eight different suffixes the local dictionary saved a few bytes, while decoding dictionaries repeatedly slowed the 32 lookups. Choose orientation on representative data.

| Data | Forward bytes | Reversed bytes | Forward write ms | Reversed write ms | Forward 32 reads ms | Reversed 32 reads ms |
|---|---:|---:|---:|---:|---:|---:|
| One shared suffix | 35,046 | 4,407 | 8.099 | 1.851 | 0.961 | 0.173 |
| Eight shared suffixes | 28,928 | 28,240 | 4.124 | 4.638 | 0.406 | 5.113 |
| One shared prefix | 4,009 | 34,990 | 1.597 | 7.849 | 0.175 | 1.020 |

This check also compares the complete reversed payload against an independently mirrored input under the default encoder, excluding magic bytes and checksum.

Run [front_bench.py](front_bench.py) from this directory to reproduce both tables, including full-sequence and indexed comparisons.

~~~sh
python3 -B front_bench.py
~~~
