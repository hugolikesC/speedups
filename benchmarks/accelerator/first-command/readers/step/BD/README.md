# Reading compact integer schedules

The reader stores up to sixteen state values in a fixed array. With d state values, each matrix contributes d plus one opening brackets after the schedule opener. Counting them gives a tentative matrix count. Before allocating, the reader checks divisibility, dimensions and the minimum remaining length for single-digit values. It still verifies every row length and delimiter.

The common path reads a digit and its comma or closing bracket together. Other values use a bounded decimal scan. Sixteen digits fit in a signed 64-bit integer. An extra digit, including one after a leading zero, fails the required delimiter check. The magnitude limit applies before the sign, so negative zero remains valid.

Three backing arrays hold numbers, row headers and matrix headers. Capped slices prevent appends from overwriting adjacent rows. The bracket count costs an extra linear pass. The format supports only plain decimal integers and JSON whitespace.
