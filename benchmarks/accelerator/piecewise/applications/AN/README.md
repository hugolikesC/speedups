# Energy for a shrinking stage backdrop

A stage technician previews a sequence of one-second lighting cues. The LED backdrop starts n tiles high and two to ten tiles wider. After each cue, the outermost row and column go dark. At cue x the active height is n minus x. Multiplying it by the remaining width gives the number of lit tiles.

Two identical controllers each handle half the original tile count, rounded up. When the active rectangle fits on one controller, the other switches off. Equality therefore uses one controller. The area test is quadratic in x. A separate cue dims the final 20 to 40 percent of the sequence, rounded up to whole cues.

Tile and controller loads are in watts. Each cue lasts one second, so summing those loads gives joules. The model assumes constant power within each brightness setting and ignores switching losses. Large dimensions exercise integer arithmetic beyond physical stage sizes.
