# Dense calibration cost difference

The specialist assumes BH's fixed formula and table order. It does not parse the expression argument. Number fields from zero. For a run row, use R = (f0 + f1) × f2. In the input, intermediate and output tables, K, H and P each equal f0 + f1. Other fields are unused.

For one selection the cost difference is

    RH(2K − 1) + RP(2H − 1) − KP(2H − 1) − RP(2K − 1)
    = R(H − P)(2K − 1) + P(R − K)(2H − 1).

Within each product the factors use disjoint tables, so their sums multiply. Lowercase r, k, h and p denote the respective totals. With table lengths nr, nk, nh and np, summing every combination gives

    r(2k − nk)(h np − p nh) + p(2h − nh)(r nk − k nr).

The run loop preserves the pairing of batches with frames. Separate sums suffice for each axis. Duplicate rows contribute individually. Extra unused tables multiply the result by their lengths. An empty table gives zero.
