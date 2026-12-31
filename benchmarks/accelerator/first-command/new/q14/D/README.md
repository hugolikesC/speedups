# Cutting a catalogue of tapered model sails

A sailmaker cuts one sample of each size for a display fleet. The catalogue has n grades starting at zero. Grade g adds g increments to the head width and offers every height from g + 1 to 2g + 1 horizontal panels. All dimensions are whole millimetres.

Each panel has the same vertical pitch. Its left and right edges each flare out by a fixed distance from top to bottom. A horizontal trimming allowance extends both sides. Multiplying pitch by the mean of the two cut widths gives the panel area in square millimetres.

The literal calculation visits every panel. A 16 mm flare adds 16, 48 and 80 mm to the first three mean widths. Since the first p odd numbers sum to p squared, the formula can sum whole sails at once.

The total excludes gaps between cuts, seam overlaps and reinforcement patches. Large grade counts exercise integer arithmetic beyond practical fleet sizes.
