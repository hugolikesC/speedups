# When the last table fills up

The capacity document fills both tables to exactly 16,384 rows. One table reverses the other and negates each entry, so a misplaced row changes the answer. Excess appends a single zero row to the second table. Both files are valid JSON. Only the first fits the row limit. The suite stays below 3 MiB by targeting the row limit within the file size allowance.

Short documents cover empty tables, reversed key order, escaped names, legal whitespace, both integer limits and negative zero in every column. Wide puts a negative integer just past a power of two in the final column. Leading adds an illegal zero. Unfinished omits an array bracket.

The standard decoder checks syntax. Separate checks inspect every value and isolate each schema violation.
