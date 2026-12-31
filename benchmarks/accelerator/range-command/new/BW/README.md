# Scoring overlapping caption windows

A caption editor checks its timing penalty across all overlapping placements. Reference windows start at frame zero and last one through n frames. A candidate can be equally long or shorter. For reference and candidate lengths i+1 and j+1, the candidate’s last frame ranges from zero through i+j inclusive. Its start therefore ranges from −j through i. Both endpoints count.

The editor charges points per squared frame of start error and per frame of lost duration. Let Q(i) be the sum of squares from zero through i. Each length pair contributes Q(i)+Q(j) squared error, so every Q occurs n+1 times. At fixed i, summing (i−j)(i+j+1) over j gives 2Q(i) lost frames.

The sum of Q over the n reference lengths is n²(n²−1)/12. This gives the aggregate with a fixed number of integer operations. The model weights placements equally and ignores caption content and clip boundaries.
