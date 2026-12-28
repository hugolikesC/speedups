# Warehouse count units for product catalog matching

A stock count import needs the unit for each line before comparing it with the product catalog. Some handheld scanners use lowercase letters. The catalog uses E for each, C for case and P for pallet. The result is a tuple of uppercase unit codes in input order, including duplicate lines. No quantities are converted.

Each input is a 16-character ASCII string. A four-digit bin and a six-digit product code are each followed by one space. Three quantity digits and a single unit letter complete the record. For example, `0017 123456 008c` records eight cases and produces `C`. The generator walks consecutive bin numbers modulo 10000, so no bin repeats within 8192 records. Products can occupy several bins.

The scalar calculation uppercases the last character. The batch calculation joins the records without separators. The unit for zero-based row i is at offset 16 times i plus 15. A single strided slice extracts those characters, then one uppercase operation normalizes the column. Each permitted letter maps to exactly one character, so forming a tuple preserves all row boundaries. The empty batch produces an empty tuple.

This approach avoids a Python function call per row and needs no lookup table. It copies the full input into a temporary string, even for repeated records. That allocation and the slice can dominate small batches or consume excess memory on large ones. The stride requires complete fixed-width records without line endings. Variable-width exports need a separate parser.
