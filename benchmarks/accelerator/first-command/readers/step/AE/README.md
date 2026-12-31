# Reading compact affine schedules

The cursor checks each bracket at the current byte before scanning for whitespace. Inside a matrix, a digit followed immediately by the expected comma or closing bracket completes a field in two bytes. Otherwise the integer reader starts at the same position. It accepts only JSON spacing between tokens, keeps a minus sign adjacent to its digits and accepts either spelling of zero. Checking each decimal prefix against its limit keeps the next multiplication within signed 64-bit range.

The state determines row width. If only one matrix could fit, the reader skips the bracket count. Otherwise it counts opening brackets to size the schedule, then independently verifies every row and delimiter. Three bounded buffers hold values, row views and matrix views. Each slice has its own capacity limit, though retaining the state also retains matrix values.

Work is linear in input bytes. This reader supports only the specified numeric schema.
