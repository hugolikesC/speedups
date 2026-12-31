# Counting fan minutes directly from the drying curves

Remaining time runs through the integers from n down to one. Each moisture test compares its square with a threshold obtained by subtracting the supplied gap from n squared. The integer square root counts the minutes at or below that threshold. Equality therefore moves the fan into the next mode. Subtracting the two counts gives the main fan duration.

Completing the square turns the exhaust test into a bound on the square of twice the elapsed time minus n. A negative bound gives no exhaust time. Otherwise the integer square root gives an inclusive radius. Only integers of the same parity as n represent whole minutes. The positive threshold excludes both endpoints.

The solver uses at most three integer square roots and returns watt-minutes. It assumes the cabinet's fixed curve coefficients and ordered moisture thresholds. Other schedules require a different derivation.
