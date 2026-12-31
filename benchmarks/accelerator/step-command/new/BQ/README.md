# Camera keyframes around a moving subject

An animation editor stores the subject’s horizontal coordinates followed
by the camera’s horizontal coordinates, all in centimetres. A tick places
one keyframe. The subject moves by the cue’s displacement. The camera
turns a quarter turn counterclockwise around the subject, keeping its
previous relative offset rotated, then receives a small framing adjustment
in world coordinates.

The cue sheet repeats after three, five, seven or nine keyframes. Each
sheet turns the relative offset by an odd number of quarter turns. Over
four sheets the four orientations of every adjustment cancel. The camera
then returns to its starting offset while the subject continues moving.

Composed linear coefficients have magnitude at most two. Each tick adds
at most 32 centimetres of translation and four of adjustment per axis,
so even the composed translations grow at most linearly. This model
leaves height, lens settings and interpolation between keyframes to the
renderer.
