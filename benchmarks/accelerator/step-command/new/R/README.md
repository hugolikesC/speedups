# Two moving spots on a stage

A lighting preview places two pools of light around a performer’s floor mark. Each cue advances the mark from front left to rear center, front right and back to the start. The four state fields give the horizontal and depth coordinates of the first spot followed by those of the second, in millimetres.

Each tick turns the first offset a quarter turn counterclockwise and the second clockwise. Both move with the mark. Subtracting the old mark and adding the new one after rotation gives the four translation constants. The literal loop applies one cue at a time.

Every composition permutes coordinates with signs and translates between two marks. Translation magnitudes stay within twice the largest mark coordinate. After twelve cues the marks and both orientations repeat. This model records target positions only. It omits travel between cues, fixture limits and beam spread.

Run `python3 -IBS -bb check.py`.
