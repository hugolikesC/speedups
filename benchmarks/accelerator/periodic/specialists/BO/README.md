# Eight stops of a planar arm

The state holds elbow and tip coordinates in millimetres and two running
sums. Each command samples the new tip. The first turn's offsets s and d
give the doubled shoulder position 2C = (s − d, s + d).

Let U run from shoulder to elbow, V from elbow to tip and W = U + V.
Write J for a counterclockwise quarter turn. The shoulder rotates both
vectors. The elbow rotates only V, first clockwise and later counterclockwise.
The first four tip positions relative to C are JW, JU + V, −U + JV and −W.
Their sum is 2JW − 2U.

Both links now point in reverse. Four more commands restore the pose
and cancel the relative offsets. Eight samples therefore add 8C for
arbitrary signed coordinates and initial sums.

The specialist combines all complete blocks in one calculation. It evaluates
short prefixes directly, adjusts the four-stop sum for three or five stops,
and subtracts missing samples for six or seven. This command order needs
constant storage and a bounded number of integer operations.
