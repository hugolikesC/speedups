# Signed stock adjustments

Two ledgers record receipts and withdrawals in four columns. The compact
document pairs opposite movements and leaves one ledger empty. The spaced
export reverses the table order, escapes letters in both names and puts
negative zero in every column. The digits case crosses powers of ten in
both directions. At capacity, both tables contain 16,384 rows. Every
column in one ledger cancels its counterpart in the other.

The below and above documents exceed opposite integer bounds by one.
The latter fails after a full table. Both decode as JSON, so the check
locates the exact offending cell. The padded withdrawal has thousands
of leading zeroes. The unclosed export lacks its last array bracket.
The standard decoder must reject both and accept their repaired forms.
