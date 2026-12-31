# Reading a bounded integer schedule

The reader rejects inputs above 128 KiB and stores the initial state in a fixed buffer. For state length d, each matrix contributes d+1 opening brackets after the schedule begins. Counting those brackets yields a candidate matrix count. The reader checks divisibility, both dimension limits and the minimum remaining length before allocating. It still checks every row width, separator and closing bracket.

Compact rows handle a single digit, optional minus and expected delimiter together. The general path accepts only JSON whitespace between tokens. A leading zero must be the only digit, including in negative zero. Seven digits cover entries and sixteen cover ticks. Any further digit fails the delimiter check, keeping accumulation within signed 64-bit range. Separate comparisons enforce each field’s bounds.

Three backing slices hold numbers, rows and matrices. Each view has limited capacity. Counting brackets costs an extra linear pass. Malformed input can still require bounded allocations before rejection.
