# Dwell samples from a planar robot arm

A calibration rig records the tool position at eight stops on a millimetre
grid. The low 32 bits of the integer seed select two link lengths, mounting
clearances and the initial direction of the straight arm.

Six integers track the elbow, the tip and the sums of sampled tip coordinates.
Dividing the sums by the number of samples gives the mean tool position for
equal dwell times. Each tick makes one quarter turn and samples the new tip.
The shoulder turns counterclockwise, the elbow bends clockwise, the shoulder
turns counterclockwise again and the elbow straightens. The direct loop
performs every turn using simultaneous assignments.

Four ticks reverse both link vectors. Over eight ticks opposite offsets
cancel, restoring the pose and adding eight times the shoulder coordinates
to the sums. Repeated transformations therefore grow at most linearly.
Each tip coordinate stays within 1,363 millimetres of zero.
The model ignores motion between stops, collisions and joint limits.
