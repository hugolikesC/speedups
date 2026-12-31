# Count opening brackets to allocate rows once

Each table and each row contributes one opening square bracket. ASCII identifier keys cannot contain that byte, even in escaped form. Subtracting the expected table count from the bracket count gives the exact row count for valid input. Before allocating, the reader checks the 8 MiB limit, the shortest possible encoding and the combined row limit.

A second pass validates every token and writes directly into one backing array. The reader matches literal identifier bytes and Unicode escapes against the supplied names, rejecting duplicates. It checks four signed integers per row, consuming at most seven digits before requiring a delimiter. This bounds arithmetic even on malformed input.

Each table gets a slice in the requested order with capacity limited to its length. Appending cannot overwrite neighbors. Keeping one table can retain the entire allocation of up to 2.5 MiB. Counting brackets also costs an extra scan, including whitespace.
