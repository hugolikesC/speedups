# Reading a bounded matrix schedule

The scanner counts commas in the state to find dimension d. After the state, the schedule contributes one opening bracket and each matrix contributes d plus one. These counts and minimum lengths bound allocations before decoding. The cursor independently checks every delimiter, row width, matrix height and the final input boundary.

Compact single digits with an optional minus sign go straight to the destination. Longer numbers use decimal accumulation. Before each multiplication the magnitude is at most ten to the fifteenth, so the next digit fits in a signed 64-bit integer even when it causes rejection. A leading zero ends the number.

Three backing arrays hold values, row descriptors and matrices. Capped slices protect neighbors during appends. Keeping one row can retain the entire values array. The extra counting pass reads the original bytes without copying them. Only this schedule format up to 128 KiB is supported.
