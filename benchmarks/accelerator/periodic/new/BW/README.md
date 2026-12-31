# Measuring empty belt length between cartons

A dispenser places one carton per tick on a packing belt with two lanes. The five readings in millimetres are the encoder position, the last carton end on each lane and each lane's accumulated empty length. At changeover both ends lie behind the encoder.

A repeating recipe selects the lane, feed distance and carton length. The encoder advances to the new carton start. The selected meter adds the distance from the previous end to that start, then the end moves to the start plus carton length. The direct loop leaves the other lane unchanged.

Consecutive placements on one lane advance by the previous length plus clearance. Each lane switch advances by half the longest length plus clearance. Returning takes two switches.

On either lane, end displacement equals cumulative new gaps plus packed length. Thus coefficients stay bounded and offsets grow linearly. The model ignores belt slip and carton deformation.
