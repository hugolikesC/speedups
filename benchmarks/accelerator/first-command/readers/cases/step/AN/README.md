# Zero work still needs complete input

A schedule exported before the first shift may have zero ticks. The idle document supplies every required value as zero. The signed example mixes legal whitespace with negative zero in the state, matrix and tick count. The limits example reaches both signed entry bounds and the maximum tick count.

The full document fits exactly 128 KiB with sixteen fields and sixteen matrices. Its last row contains seventeen zeros. Replacing the row contents with spaces keeps the file size unchanged but leaves an invalid empty row.

An empty schedule and a missing tick count both produce valid JSON with the wrong shape. Omitting the schedule between commas breaks JSON itself. The checker decodes each document, checks dimensions and integer bounds, and compares complete answers without running any shifts.
