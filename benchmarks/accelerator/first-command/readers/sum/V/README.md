# Bounded table reader with one row buffer

Each valid table and row contributes one opening bracket. ASCII identifiers cannot contain that character. A byte count minus the number of tables gives the exact row capacity. Before allocating, the reader checks the file limit, total row limit and minimum space for that many rows. Malformed input can still reserve up to 81,920 rows.

The second pass validates every token and enforces the separate table limits. It matches decoded keys against unused names and stores slice headers in the requested order. Even empty slices are non-nil. Each slice ends at its own capacity so appending cannot overwrite another table. Keeping one table alive may retain the whole buffer.

A leading zero ends a number immediately. Every additional digit of a nonzero magnitude must keep it within one million, preventing overflow. The reader assumes distinct ASCII identifiers and reports failure without a diagnostic location.
