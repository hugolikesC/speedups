# Water meter readings across shifts

A workshop forecasts water use over three eight-hour shifts per day. The main meter counts ten-litre pulses. Opening and meter hold the previous and current cumulative readings. The final three fields predict pulse counts for the next three shifts in order. Each step advances the meter and rotates this profile.

Cooling consumes a fixed number of litres per shift. Subtracting it from the measured increase gives the other water use. Both litre totals start at the beginning of a reporting period. The generator starts the forecast after zero to ten complete days.

Over t shifts, each pulse count contributes at most ceil(t / 3) times. The largest coefficient is bounded by ten times this ceiling for positive t, below 53 bits through 10¹⁵ shifts. This projection assumes a repeating schedule, steady cooling and no meter rollover.

Run `python3 -IBS -bb check.py` to compare the literal loop with daily totals.
