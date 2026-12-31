# Lamp positions after a moving stage turns

The hub advances horizontally by the same signed distance at every cue. Its final horizontal coordinate is the initial coordinate plus the cue count times that distance. The vertical coordinate and travel setting stay fixed.

For either lamp, let u and v be the initial horizontal and vertical offsets from the hub. Subtracting the new hub from the lamp’s updated position gives (−v, u). Both lamp assignments read the same old hub. Repeating the offset rule gives (−u, −v), then (v, −u), then (u, v). The remainder after division by four selects the final orientation. Expanding the offsets lets both lamps share two translation constants.

The formula returns all seven integers, including for zero cues, coincident lamps and reverse travel. It uses one multiplication and a bounded number of integer operations. Their cost depends on operand size. This shortcut assumes a fixed quarter turn and constant travel. The checks independently compose a linear transformation built from single cues and compare full states through 10¹⁵ cues.
