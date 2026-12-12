# Ordered JSON scenario validation

Call `validate(frames)` to get one complete compact UTF-8 JSON reply per record, in input order. Each reply comes from a fresh standard library JSON encoding with insertion order preserved, literal non-ASCII text and no added whitespace. The final strict UTF-8 encoding rejects surrogates.

Both `validate` and `digest` check a whole benchmark scenario. A plain list must contain 60–250 plain dictionaries of 1–400 fields each, totaling 1,500–40,000 fields. At least one ordered sequence of keys must differ from the first. A change of order alone qualifies. The sum of reply lengths must be strictly below 4 MiB.

Keys must be plain strings. Values may be plain strings, signed 64-bit plain integers, booleans or `None`. Strings may contain up to 4,096 Unicode scalar values. Empty strings and U+0000 are valid. Wrong types raise `TypeError`. Invalid characters, ranges or scenario structure raise `ValueError`. These size and variation limits apply to generated scenarios only.

## Input fingerprint

`digest(frames)` returns lowercase hexadecimal SHA-256. It performs the same checks and hashes the input independently of JSON formatting. Start with the ASCII bytes of `objects-v1` and one zero byte. Append records in order. Each starts with a two-byte unsigned field count followed by the key and value of each field in insertion order.

Strings use a two-byte unsigned UTF-8 byte count followed by the unmodified UTF-8 bytes. Keys use this format directly. Each value starts with one ASCII tag. The tag `s` precedes a string, and `i` precedes an eight-byte signed two’s complement integer. The tags `t`, `f` and `n` stand alone for true, false and null. All integers use big-endian order. The field counts and string lengths make the stream unambiguous through the last field.

Run `python3 -B check.py` with Python 3.10 or newer. The checks include hand-built JSON and binary examples, exact bounds, order changes and hostile invalid inputs.
