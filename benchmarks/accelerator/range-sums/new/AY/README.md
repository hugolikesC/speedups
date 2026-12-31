# Length error across cloth sample windows

A textile mill prints registration marks every 100 millimetres along a roll. A sample window starts and ends at two different marks. The mill wants to compare printing setups across all possible windows of complete repeats.

The fitted displacement of mark k from its nominal position is a times k plus b times k squared, in micrometres. The seed selects the initial slope and curvature. Subtracting the displacement at the start from that at the end gives the sample’s signed length error. Squaring this difference before summing keeps stretched and shortened samples from cancelling. The result is in square micrometres.

The reference records each new mark and compares it with every earlier mark. Overlapping windows count separately. The quadratic fit models gradual drift and omits abrupt slips. Very large rolls exercise the arithmetic beyond the physical calibration range.
