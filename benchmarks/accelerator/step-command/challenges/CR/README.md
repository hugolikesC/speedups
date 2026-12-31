# Eight controls for repeated counter updates

The expected tuples in stress.py come from the following identities. C(n,k) denotes a binomial coefficient.

- **interrupted** stops after a shear and a rotation at (−7, 7, 10). The two unused steps would undo both changes.
- **reset** adds (2, 2, −3) to the first three counters per pair and replaces the fourth with the old second. Two pairs and one more step give (1, 11, 16, 0).
- **ceiling** sums the first t positive integers plus one on every odd tick, starting at −1. At t = 2³² − 1 the result is 2⁶³ − 1.
- **floor** hides a triangular recurrence. The gap y − x starts at two and increases by four. Subtracting each old gap gives x = −2t², exactly −2⁶³ at t = 2³¹.
- **folded** stores even levels before odd levels. Pascal’s identity advances each level k from C(16,k) to C(16+t,k).
- **rotating** adds two to x, the new x to y and minus three times the old y to z per period. Summing these differences yields a cubic. One final step returns (y, z, x+2).
- **alternating** reorders fields as first, third, second, fourth and subtracts (2, −3, 5, −7). Each centered field negates itself and adds its predecessor, taking zero before the first. The binomial expansion ends at degree three.
- **transfers** swaps balances with opposite offsets. Pairwise offset differences sum to 147573 per sixteen steps, gained by the first balance and lost by the second.

The checker compares literal prefixes with homogeneous matrix powers. For each period matrix P of dimension m it verifies P(P² − I)ᵐ = 0. Consequently both parity sequences have vanishing mth differences after the initial period. Every intermediate phase applies a fixed affine map, preserving polynomial growth.
