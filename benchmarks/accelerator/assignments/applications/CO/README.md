# Comparing wheel counters on a model train

A calibration trolley records signed encoder pulses from a powered axle and a freely rolling idler every 100 milliseconds. Each drive pulse represents 200 micrometres and each idler pulse represents 250. Negative counts indicate reverse travel. The position display uses the idler. The error display shows drive travel minus idler travel.

The idler adds a fixed count per sample. The drive alternates between two counts to represent fractional pulses per sample at steady speed. Each update counts the current pulses before swapping the drive increments. Both displays then use the new totals.

Over t samples the first drive increment occurs once more than the second when t is odd. Both counters grow at most linearly. Transformation coefficients through a quadrillion samples need at most 58 magnitude bits. The model excludes acceleration, direction changes during a run and counter wraparound.
