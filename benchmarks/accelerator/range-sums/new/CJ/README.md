# Distances between hiking rest stops

A trail planner lists every one-way walk between two distinct rest stops along a single path. The report totals the metres covered if hikers take each walk once. Number the stops from zero at the visitor centre. For each destination, the inner loop visits every earlier departure stop. Fewer than two stops give a total of zero.

The seed chooses a first gap of 250 to 750 metres. Each successive gap grows by the same even increment of 2 to 24 metres as facilities become sparser. The distance equals the number of gaps times the mean of the first and last gap lengths. Even growth keeps that mean integral.

The model assumes regular spacing growth and ignores detours and elevation. Very large stop counts exercise the arithmetic beyond realistic trail sizes.
