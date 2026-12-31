# Moving a window across a concert backdrop

Two animated panels reveal a strip of video between them. The state holds
the left and right edges of the opening in eighths of a pixel, then the
centre speed and the rate of change of the half-width in those units per
tick. One tick advances the animation by an eighth note.

Both edges follow the centre. The spread moves them in opposite directions.
After the move, the cue changes both rates for the next beat subdivision.
The first phrase widens the opening and the second closes it by the same
amount while the centre continues travelling.

Each complete sheet restores both rates. Its displacement therefore repeats
exactly. The edges move at most 104 units per tick, and composed coefficients
and offsets grow at most linearly. Coordinates stay on an unbounded virtual
canvas. The renderer handles clipping and interpolation between poses.
