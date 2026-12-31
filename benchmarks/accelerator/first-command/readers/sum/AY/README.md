# Reading dense tables of signed integers

The reader places each table directly in the slot for its expected name. It compares decoded key bytes with the supplied ASCII identifiers. Only Unicode escapes can spell identifier characters. A non-nil empty slice marks a present empty table, so an escaped duplicate also fails.

Each row requires four fields and the exact separators. The scanner accepts an optional minus. An initial zero ends the magnitude immediately. Otherwise the scanner consumes at most seven digits. An extra digit fails the separator check. Checking the magnitude against one million before applying the sign keeps even very long digit strings from overflowing the accumulator.

Empty and single-row tables need no counting pass. For longer tables, each opening bracket before the next quoted key denotes another row. The reader bounds that count before allocating once and validates every row. This linear scan relies on the fixed numeric schema.
