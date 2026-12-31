# Repeated prefixes with late errors

Each valid document has a partner that changes only its ending. An export with two empty tables loses its closing brace. A spaced export uses escaped table names and signed zeros. Its partner adds a second digit to the final negative zero.

The bands repeat ten rows with identical first three columns and varying final digits. The last row reaches the lower integer bound. Its partner changes the last digit to go one below that bound.

The largest export repeats four rows until red has 16,384 entries. Blue already holds one row. One more red row exceeds the per-table limit.

The checker decodes names before checking uniqueness, compares complete tables and verifies that repairing each late error restores the original bytes.
