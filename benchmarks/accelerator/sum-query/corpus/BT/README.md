# Predicting preview width from path length

If a document viewer reuses another document's line buffer size because their
paths have equal byte lengths, how large are the sizing errors? Each ordered
pair with equal path lengths contributes the squared difference between the
two maximum line lengths in bytes. The total is in squared bytes. It penalizes
underestimates and overestimates equally. Byte counts measure buffer space.
Visible column widths depend on rendering.

The two layouts may represent separate snapshots. Repeated rows count
independently, even with identical document IDs. The specialist groups the
smaller layout by path length and stores each group's count, sum of widths
and sum of squared widths. Expanding the squared difference lets one lookup
account for all matching rows. When both names refer to the same tuple,
those three totals already determine the result.
