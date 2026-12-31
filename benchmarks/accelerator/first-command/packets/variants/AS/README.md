# Bakery dispatch without a route index for small requests

For up to three journeys, the solver skips all three route arrays. Short journeys follow departures directly. Longer ones use the largest successor to identify the cycle and sum its costs once. This works because route IDs are consecutive from zero and loading bays have no incoming edges. Larger batches index the cycle.

Tray inventory uses one remainder to locate the latest issue after all original batches return. Pack codes are consecutive and tray times follow a linear schedule. The three-journey cutoff is a heuristic.
