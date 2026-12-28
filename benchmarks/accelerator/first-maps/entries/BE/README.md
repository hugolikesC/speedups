# Numeric style keys for a layout renderer

A layout editor gives each style a four-character tag. The renderer looks up styles by an unsigned 32-bit key with the first character in the most significant byte. For example, the four ASCII bytes in `TEXT` give `0x54455854`. A space counts as a character, including at the end of a padded tag. A layer list can use the same style many times and needs a key at every position.

Each input is exactly four printable ASCII bytes. The synthetic catalogue uses a family letter and three hexadecimal digits, as in `T02A`. The digits are part of the tag and keep their ASCII values. Sixteen families and 4,096 suffixes give 65,536 distinct combinations. The generator walks that space with an odd stride, which is coprime to 65,536. The walk cannot repeat within the requested 8,192 tags.

## Batch conversion

The single-item operation uses `int.from_bytes` in big-endian order. The batch version joins the tags without separators and constructs a fresh `Struct` to unpack the buffer as successive big-endian unsigned integers. Each field consumes exactly four bytes, so its boundaries coincide with one original tag. Unpacking produces the required tuple in layer order.

Batches shorter than four use the single-item operation directly. If the first and last tags agree, the function checks the entire tuple for equality before converting a uniform batch once.

Both approaches do linear work. Joining needs a temporary buffer and unpacking creates separate integers even for repeated tags. Setup can dominate small batches. Equal endpoints can trigger an extra scan, and a small mix of recurring styles may favor a dictionary. Variable-width tags would break the alignment assumption.
