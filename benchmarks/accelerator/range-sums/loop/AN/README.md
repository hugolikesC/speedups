# Engraving head travel on a calibration plate

An engraver cuts a square grid of test patterns. Row r contains one central stroke and r parallel strokes on each side in every cell. Moving one column right increases the central stroke length by a fixed amount. The outer strokes grow with the square of their distance in positions from the centre, giving each pattern a parabolic edge.

For each stroke the head lowers, cuts forward, lifts and returns to its starting point at clearance height. The answer counts both horizontal moves and both vertical moves in micrometres. It excludes travel between marks and cells.

Each column has n² strokes. For each positive offset k, both sides include that offset in n − k rows. Summing the squared offsets gives n²(n² − 1)/6 per column. The specialist combines this with the arithmetic progression of central lengths. Very large grids test integer arithmetic beyond physical plate sizes.
