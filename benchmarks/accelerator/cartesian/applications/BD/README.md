# Makeup water for an irrigation circuit

A reservoir supplies every tray on each watering pulse. Wider trays have more outlets with lower individual flow and tend to have longer delivery delays. Each pulse records valve duration, pump startup time, regulator setting and the fraction returned to the reservoir. Long restarts alternate with runs of shorter pulses. Occasional rinses bypass recovery.

A regulator step changes each outlet’s flow by its calibrated slope in microlitres per second. Subtract both delays from valve duration in seconds. Multiply by outlet count and adjusted flow to obtain microlitres. Multiplying by the unrecovered parts per thousand gives nanolitres of makeup water.

The model assumes a linear response, no startup losses and one recovery fraction across all trays per pulse.
