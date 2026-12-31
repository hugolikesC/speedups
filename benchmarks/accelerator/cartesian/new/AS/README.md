# Checking inspection lamp exposure

A camera operator wants to know how closely interchangeable lamps and controllers deliver a target exposure. A probe at a fixed test patch records a dark reading and three power levels in microwatts. Lamp efficiency affects all levels together. Each controller log records three durations in milliseconds and the preset target in nanojoules. A delayed switch transfers time between adjacent stages.

For each pairing, subtract the dark reading from each level, multiply by its duration and add the energies. Square the difference from the target so opposite errors cannot cancel. Dividing the sum by the number of pairs gives mean squared error in squared nanojoules.

The model assumes independent equipment samples, instantaneous switching and constant power within each stage.
