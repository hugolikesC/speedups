# Timing a trolley from any stop

Each desk starts a round of consecutively numbered stops. The last shelf leads back to the desk. Up to eight intake stops follow the shelves in storage order. Each intake branch visits at most three stops before the lift takes the trolley to the desk. Four successor lookups therefore locate the round from any starting point.

The specialist indexes a section on its first long request. A prefix sum gives elapsed seconds between consecutive labels. On the round, the starting offset is the distance from the desk. On a branch, use the negative distance to the desk and add the branch and lift charges separately. Dividing the adjusted step count by the round length gives complete laps and the final shelf offset.

Short walks run directly. Sparse queries use a dictionary to avoid allocating an index for every state. Total expected work is linear in stops plus requests. Relabeling the graph can invalidate these shortcuts.
