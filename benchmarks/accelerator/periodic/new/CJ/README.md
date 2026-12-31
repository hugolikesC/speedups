# Correcting uneven train departures

A timetable editor replaces alternating long and short departure gaps with equal spacing and shifts the reference departure slightly. One tick advances to the next paired train. The pattern contains four to ten trains, with higher expected boardings after longer gaps.

The first two fields are old and revised departure times in seconds from a common origin. Neither clock wraps at midnight. After advancing both clocks, subtract the old time from the revised time. Add this signed difference to the third field in seconds and its product with expected boardings to the fourth in passenger-seconds. Positive values mean later departures.

The two plans span equal time over each complete pattern. Their relative offset therefore repeats. Both accumulated totals and the coefficients of repeated updates grow at most linearly. Opposite shifts can cancel. These totals describe scheduled time changes with fixed passenger counts, excluding actual delays or changes in demand.
