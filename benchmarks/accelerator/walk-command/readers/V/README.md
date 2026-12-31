# Sizing workflow arrays separately

The reader finds the first closing bracket and counts commas before it to size the successor slice. The cost slice uses that same count. Opening brackets inside the final array count query pairs. Minimum byte lengths and the 200,000 entry limits constrain each allocation before it occurs. Padding never enlarges a result slice. Invalid data can still trigger bounded allocations before rejection.

On a 64-bit system the maximum element storage is 1,600,000 bytes each for successors and costs plus 3,200,000 for queries, excluding allocator rounding. Empty queries return a nonnil slice.

The parser checks every delimiter, sign, field range and trailing byte. It consumes up to sixteen decimal digits in pairs, keeping intermediate values within int64. A leading zero ends the number immediately, including negative zero. Extra digits then fail the delimiter check.

The scans take linear time. This fixed integer format excludes general JSON values and inputs over 16 MiB.
