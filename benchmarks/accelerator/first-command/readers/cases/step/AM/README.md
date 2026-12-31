# Reading a schedule at the byte limit

Tiny uses one field and one matrix. Signed puts negative zero in the state, a matrix and the tick count. Near ends one byte below 128 KiB after trailing whitespace. Ceiling uses all 16 fields, 16 matrices and the maximum tick count. Its first coefficient splits across a 64 KiB read boundary immediately after the minus sign. The final bracket occupies the last permitted byte.

Oversize adds one legal space to Ceiling. Unclosed replaces the final bracket with a space. Leading adds a zero to a negative zero. Overflow ends with a 513-digit tick count that could wrap to zero in fixed-width arithmetic.

The check decodes JSON independently, verifies every array shape and integer bound, compares complete answers and distinguishes syntax failures from size and range violations.
