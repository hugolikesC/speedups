# Fan energy while ceramic pieces dry

A pottery studio estimates the electricity used by a drying cabinet during one batch. Each minute starts at index x, counting from zero. Adding the controller and fan power in watts across n minutes gives watt-minutes. Divide by 60 for watt-hours.

The program uses the square of the remaining time fraction as a moisture indicator. Wet pieces receive gentle circulation. At the first threshold the main fan speeds up, then drops to idle at the lower threshold. A separate exhaust fan runs while the product of elapsed and remaining time fractions meets or exceeds a third threshold. This selects a window around the middle of the batch.

Seeded settings vary the power readings and thresholds. Integer comparisons preserve exact decisions on threshold minutes. The indicators describe a programmed schedule. They do not measure clay moisture or account for room conditions, heating or cabinet loading.
