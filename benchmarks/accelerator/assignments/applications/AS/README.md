# Lighting positions on a moving truss

A stage designer previews cue endpoints from above. A spotlight and a wash light occupy separate mounting points on a rotating truss. All coordinates are in millimetres. Each cue rotates the truss a quarter turn counterclockwise and moves its hub along the horizontal rail by the signed distance `travel`. The initial layout uses a 25 mm grid.

Both lamps need the old hub position. Each pair of coordinates changes simultaneously, and the hub moves last. The check compares the assignment syntax with the literal loop and calculates each expected position from the initial offset and the cue count modulo four.

After t cues, the hub has moved t times the travel distance. Rotation only swaps and negates offsets. Every coefficient has magnitude at most max(t, 2), and coordinates fit in 70 magnitude bits through a quadrillion cues. This layout model ignores rail limits, acceleration and collisions between cues.
