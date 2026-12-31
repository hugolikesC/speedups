# Compact schedules at the size limits

Tiny uses the shortest legal schedule. Dense fills all sixteen matrices with single digits. Each row has seventeen coefficients and each matrix has sixteen rows. The complete document takes 9,287 bytes. Signed keeps the same shape while varying integer widths, reaching both coefficient limits and the maximum tick count. Padded fills the 128 KiB allowance with legal whitespace and spells zero with a minus sign in all three fields.

Clipped drops the closing bracket. Leading adds a zero before the final coefficient. Wide inserts an extra coefficient in the last row. Overflow supplies a 502-digit tick count.

The check decodes with Python’s JSON reader, verifies exact list shapes and integer bounds, and checks that repairing the late edits restores the dense document. No schedule runs.
