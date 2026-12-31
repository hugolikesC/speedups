# Conveyor mass and carrying time

A packing line feeds four carton types in a fixed order. The belt has three positions. Each tick starts with a dwell while the next carton is prepared. The conveyor then advances one position, releasing the oldest carton and loading the new one.

The first three fields record the current carton masses in grams, starting at the infeed. The fourth counts grams shipped since the shift began. The fifth accumulates the mass carried during each dwell times its duration in seconds. This distinguishes runs that ship the same weight but hold heavy cartons for different durations.

The belt starts loaded. Each original carton contributes to at most three dwells and exactly one discharge over a full cycle. Composed coefficients therefore stay bounded and offsets grow at most linearly. Each carton weighs at most 5,019 grams and each dwell lasts at most seven seconds. The model assumes fixed packing times, instantaneous movement and no empty positions or stoppages.
