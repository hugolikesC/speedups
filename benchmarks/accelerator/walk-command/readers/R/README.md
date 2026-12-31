# Reading bounded workflows in Go

Read walks the original byte slice without changing it. Counting commas before the first closing bracket gives the state count. Counting opening brackets in the request section gives the pair count. Both counts must fit the remaining bytes and the 200,000 entry limits before allocation. These extra scans let the reader allocate three exact output slices. It still checks every delimiter, array length and numeric range.

State indices and costs consume at most seven digits. A leading zero ends a number, including negative zero. Another digit then fails the delimiter check. Ticks consume at most sixteen digits, so conversion fits a signed 64-bit integer before the tighter range check.

Long ticks with sixteen available bytes use two little-endian loads. Byte masks locate the first non-digit. Shifts align the last eight digits, and fixed arithmetic combines pairs and groups of four. Short inputs use scalar loops. This reader accepts only the specified integer arrays within 16 MiB.
