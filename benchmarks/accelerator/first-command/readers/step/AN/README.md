# Sizing the schedule before reading its rows

The state supplies dimension d. Each matrix opens d+1 arrays and needs
at least 2(d+1)² bytes including its following delimiter. If two matrices
could fit, the reader counts remaining opening brackets to predict the
schedule length. Otherwise it tries one matrix. Both d and the matrix count
must be between 1 and 16 before allocation. The parser checks every dimension,
separator, number and closing bracket. Only JSON whitespace can follow.

The two smallest single-matrix shapes use one backing object each. Other
shapes use three arrays for integer values, row headers and matrix headers.
Each slice has its capacity capped at its length. Appending cannot overwrite
another row, though retaining one row keeps the shared values alive.

A zero consumes one digit even after a minus sign. Larger magnitudes are
checked after each digit. The largest intermediate is at most 10¹⁶+9,
within signed 64-bit range. This parser relies on the bounded integer
format and rejects inputs over 128 KiB.
