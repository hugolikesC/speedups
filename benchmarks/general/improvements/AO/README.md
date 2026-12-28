# Factoring repeated byte records before expansion

Suppose a job maps each input byte to a fixed string of output bytes for the duration of that job. The string can have different lengths for different inputs. The answer is their concatenation in order. This includes palette expansion, octal quoting, signed sensor conversion and unsigned byte counters. The same approach could expand a recurring sequence of label codes into printer commands, provided that each label has a fixed encoding independent of what was printed before it.

## Verify a repeating block once

For at least 512 input bytes the converter searches for the first 256 bytes again within the first 512. A hit proposes a period p of at most 256 bytes. These bounds limit discovery work when repetition is absent. They can miss larger patterns.

Let U be the first p bytes. Reserve the last block, which can be short, and count nonoverlapping occurrences of U in the remaining prefix. If the prefix has length qp and contains q copies, those copies occupy every position. They must start at zero and continue without gaps. A prefix match alone would give no such guarantee.

For a verified input consisting of q copies of U followed by T, the answer is q copies of the expansion of U followed by the expansion of T. This follows directly from independence of records and associativity of concatenation. For instance, the two codes 127 and 128 produce three bytes, so a repeated pair advances the output by three regardless of input position. Stateful encodings, context-dependent escapes and per-position settings can violate the rule.

An identical last block joins the repetition. Otherwise the converter processes the tail separately, including its own table setup when needed. A final join uses at most 64 references to one enlarged group of records, one leftover group and the tail. If a group holds g copies, the extra group buffers contain fewer than 2g copies altogether. This avoids a list entry for every repeated byte and avoids building a full repeated prefix just to append a small tail.

## Converting the remaining codes

The fixed-width paths build on **transposed translation tables** and **expanding byte records from known formats**. The latter already packs the RGB and sensor columns with explicit byte order, constructs octal digits in runs and fills backslashes together. Those format-specific shortcuts carry over. Small batches below 16 codes use direct conversion.

Each translated column now comes from a single mutable source copy. Its result is already a bytearray when assigned to a strided bytearray slice. This trades one input copy for potentially avoiding a conversion of each immutable column on interpreters that otherwise copy it for assignment. There is no portable guarantee about those internal copies. An RGB palette with identical red, green and blue columns needs one translation and three writes. Ordinary color still needs three translations and three writes.

### Two slots even with all byte values present

An unsigned byte below 128 encodes as itself. Every high byte encodes as itself followed by 1. An all-low input can return immediately. The known-format approach uses a spare padding byte or a three-slot representation when four probes fail. The two-slot scheme can reserve 127 even if it occurs.

- If 127 or 0 is absent, use the missing value as padding after low codes and put 1 after high codes. Delete the padding.
- Otherwise reserve 127. Write low codes below 127 with padding, write 127 as the pair (255, 0) and write high codes with 1. Delete all padding and replace each (255, 0) with 127.

After deletion every 255 begins a pair. A real 255 has second byte 1 and an escaped 127 has second byte 0. No record ends in 255, so the replacement cannot straddle records. The general requirement is an otherwise impossible, unambiguous escape sequence. This particular pair depends on the counter format.

For m converted codes, h high codes and c escaped codes, the staging buffer has 2m bytes, compaction leaves m + h + c and recovery leaves m + h. The three-slot fallback alone stages 3m. These figures exclude the source copy, probes, translated columns, replacement buffers and final immutable copy. On an input with 512 copies of 127, 511 zeros and one 128, the rival can use absent 255 directly. Here recovery processes 512 escapes and reduces 1,537 intermediate bytes to 1,025. The extra work can lose.

## Work and limits

An alphabet of 256 bytes repeated 32 times gives the following checked counts for each format. The last two rows change a single input byte.

| Input | Codes presented to conversion by the known-format approach | Codes presented after factoring |
| --- | --- | --- |
| Exact repetitions | 8192 | 256 |
| Last byte changed | 8192 | 512 |
| First byte of block 17 changed | 8192 | 8192 |

For exact repetition the verifier still checks a prefix of 7,936 bytes and compares the 256-byte tail. The returned RGB, octal, sensor and counter answers respectively occupy 24,576, 32,768, 16,384 and 12,288 bytes. For the middle edit the failed verification adds work before full conversion. None of the eight generated jobs on seeds 1 and 2 factored. On those inputs the case for a gain depends on column handling and padding costs.

With bounded record widths and the bounded search window, worst-case work and space remain linear in input length. Every materialized answer still requires its full output size. Copies, allocations, table construction and native search costs matter. These counts establish no elapsed speed advantage.

## Checks

Pass the reviewed original module and then the reviewed competing module as the two arguments to `check.py`. An independent arithmetic encoder checks the full bytes and exact type from Direct, Strong, Optimized, the known-format competitor and the new converter. The checks cover both generated seeds, size boundaries, calibration extremes, grayscale and constant palettes, changed and partial blocks, a period beyond the search limit, dense escapes and all 65,536 ordered pairs of input byte values for counters.
