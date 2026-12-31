# Forecasting contiguous depot tours

Each circuit occupies consecutive states. Only its last stop returns to the depot. A yard or inspection also points backward, but the preceding array entry never points into it. This identifies at most two transfer departures before a circuit starts. A single-stop circuit points to itself.

The solver keeps departure prefix sums for the most recently requested circuit. A miss walks back to the depot and reads at most 36 stops, including any absorbed spare. Even alternating tours take linear work in the request count and constant temporary space.

Add the starting offset to the remaining stage count. Division by circuit length gives the number of depot crossings and the final offset. Charge whole laps plus the final prefix minus the starting prefix.

A bound on mean lap cost protects signed 64-bit multiplication. Larger signed costs use exact big integers. Each result owns its digits. The layout and circuit limit are required.
