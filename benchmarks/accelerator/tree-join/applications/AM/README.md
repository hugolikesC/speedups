# Calibration paths across seating blocks

A venue operator tests microphone and speaker combinations for each seating block. Halls contain 12 to 36 blocks, with the final hall trimmed to fit. Each block contributes one microphone to a shared input bank and one speaker to a shared output bus. The two wiring boundaries can differ. Replacement units can use different models from the usual hall equipment.

A test selects a block, any microphone in its bank, any speaker on its bus and one approved setting for each device model. Identical block records still describe separate blocks. Signed coefficients multiply along a path, with negative values indicating polarity reversal and zero indicating silence. Results group by hall.

Banks contain at most five microphones and buses at most six speakers. Each model has one to three settings, giving at most 270 paths per block. The sum is a diagnostic score. It ignores propagation delays and room acoustics.
