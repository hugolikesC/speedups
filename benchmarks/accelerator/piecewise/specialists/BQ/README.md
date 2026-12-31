# Summing guide wear by speed band

Let L be the last index. The drive request reaches threshold h exactly when (2x − L)² ≤ L² − 4h. A negative right side means no qualifying positions. Otherwise its integer square root s gives the first index by rounding (n − s) / 2 down. Symmetry gives the last index as L minus the first.

Start with the slow rate everywhere. Add the medium increase on the lower band and the fast increase on the higher band. Each band's mean index is L / 2. This gives the signed linear load total directly. Below the neutral position, reversing the displacement sign adds an arithmetic series.

Subtract the allowance before multiplying by pitch. Charge each distinct endpoint once, including a single position only once. Empty sweeps cost zero. This fixed model requires at most two integer square roots. The independent check finds transitions by binary search and sums each stretch from its endpoint scores.
