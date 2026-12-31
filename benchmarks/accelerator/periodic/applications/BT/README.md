# Energy used by two repeating light fades

A lighting desk repeats a cue list every five to ten ticks. Each tick lasts
250 milliseconds. The state holds warm power in watts, its change in watts per
tick, cool power and its change, then cumulative energy in millijoules.

A cue adjusts both rates before advancing power. The lamps hold their new
levels for the entire tick, so the meter adds 250 times their combined watts.
Each matrix uses only the previous state. The direct loop instead updates
rates, powers and the meter in sequence.

Each preset chooses two ramp lengths and a starting phase per bank. Opposite
legs traverse equal wattages. Powers and rates return after every period.
Energy grows linearly. Even for other starting values, rates stay bounded,
power grows at most linearly and energy at most quadratically. Each initial
rate contributes a coefficient of `250 t(t+1)/2` to energy after `t` ticks.

The model assumes exact electrical power settings. It omits dimmer losses
and continuous transitions between ticks.
