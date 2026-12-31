# Squared transfer distances from fixture summaries

The solver checks the fixed expression for the tray and rack. Each row contains two local coordinates, seat height and approach clearance in micrometres. Add the last two fields within each row before squaring. This preserves their correlation.

For each fixture collect its coordinate sums and the sum of its squared point lengths. Rotate each rack point from (a, b) to (−b, a) and translate by (600000, 80000). Rotation preserves squared length. Translation adds twice the offset dotted with the rotated sum, plus the rack size times the squared offset length. Apply both operations to the summaries.

With n tray visits and m rack visits, multiply the tray and transformed rack squared totals by m and n respectively. Subtract twice the dot product of the coordinate sums. This expands every squared distance exactly. Any unused trailing tables multiply the answer by their lengths.

Below 32 rows a single loop suffices. Larger fixtures use three column scans and temporary vectors.

Run `python3 -IBS -bb check.py path/to/workload.py`.
