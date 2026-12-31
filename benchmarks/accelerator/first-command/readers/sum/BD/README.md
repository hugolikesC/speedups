# Reading four-column integer tables

After checking the 8 MiB limit, the reader finds the final non-whitespace byte and requires a closing brace. The cursor never consumes that brace. Even a truncated number therefore encounters a non-digit before the buffer ends. Compact single digits can go directly to the expected separator. Longer magnitudes consume at most seven digits before the range and separator checks. A leading zero ends the magnitude.

A preliminary count of row openings sizes one allocation per nonempty table, capped at 16,384 records. The scanner still verifies every row and delimiter. Both passes read the original input without modifying it.

Each key selects an output slot in the requested order. Only Unicode escapes can spell escaped ASCII identifier characters. Comparing these directly with each expected name avoids a decoded key buffer. Even an empty table marks its slot as occupied, so alternative spellings cannot bypass duplicate detection.
