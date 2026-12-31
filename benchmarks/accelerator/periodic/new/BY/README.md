# Rotating squads in a training arena

One tick resolves one gate in a repeating five-gate level. The first three fields hold the strength of the party leader, supporting fighter and reserve. The next two hold the defending guard and relief guard. The final field accumulates the signed score in strength points.

Each gate counts the opening leader once or twice, adds support strength, then subtracts the active guard’s strength and the gate’s armour. The leader gains training points and moves to reserve. Support takes the lead and the reserve moves into support. The defending guard also gains strength and swaps with the relief guard. Both groups keep rotating across laps.

Each strength follows one previous fighter plus a fixed bonus, so strengths grow at most linearly. The accumulated score grows at most quadratically. This practice mode continues through negative scores and assumes scripted bonuses without combat losses or strength caps.
