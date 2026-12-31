# A forward scanner for workflow arrays

The reader follows the three arrays in order, checking every separator and skipping only the four JSON whitespace bytes between tokens. A minus must immediately precede a digit. Both zero spellings consume exactly one digit. Any extra digit then fails the punctuation check.

Indices, charges and durations consume at most six, seven and sixteen digits respectively. Even the largest intermediate fits a signed 64-bit integer. The reader checks field bounds before narrowing an index. Tracking the highest successor lets it validate all destinations when the first array closes.

Successor and query buffers start with at most 64 slots. They grow geometrically within the record limits and bounds implied by the available bytes. The cost array uses the exact state count. Growth can copy earlier entries and leave spare capacity.

Scanning takes linear time without modifying the input. This fixed grammar accepts neither general JSON numbers nor additional fields.
