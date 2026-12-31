# Reading four-column tables with a compact row path

Read compares keys with up to five distinct ASCII identifiers. Literal names match directly. Escaped names are compared while decoding, leaving the input unchanged. Among JSON escapes, only Unicode escapes can spell identifier characters. A non-nil output slot marks a name as seen, even for an empty table.

For nonempty tables, the next key quote bounds the search for row openings. The last table uses the remaining input. A minimum length check and the 16,384-row limit bound allocation before parsing. Every row still needs four integers and the prescribed separators.

Compact rows require no whitespace scanning. On a mismatch the reader retries that row and finishes its table accepting only JSON whitespace between tokens. Both paths accept negative zero and enforce the magnitude limit of one million. Any digit after a leading zero or the seventh digit fails the separator check.

Work is linear in input bytes. The reader accepts only this schema and at most 8 MiB.
