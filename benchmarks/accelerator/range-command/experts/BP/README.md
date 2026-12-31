# Counting bytes for concert program previews

Each preview has four ordered endpoints. The two exterior page counts and the three gaps between endpoints sum to n−1. Every split gives one preview, so there are n(n+1)(n+2)(n+3)/24 previews. By symmetry each gap averages (n−1)/5. One gap adds detailed pages to the mandatory highlighted page. Two gaps add thumbnails.

Five times the mean byte count is therefore five headers plus n+4 detailed pages and 2(n−1) thumbnails. The solver cancels the combined denominator of 120 before multiplying large factors. Four consecutive lengths supply 24. If none supplies five, n+4 and n−1 are both multiples of five.

At most a trillion pages and the specified RGB dimensions keep each length within 40 bits and the weighted byte count within 60. Fixed-width products retain every carry, and a fresh big integer holds the exact total. Compression and image reuse would change the calculation.
