# Staffing a parcel sorting rehearsal

A depot rehearses every tally for loads from zero through n − 1. At load k the narrow lane receives k packages and the wide lane receives 2k. Each lane flags any number for review. The team pools the flagged packages and repacks any number of them. Each tally counts once regardless of package identity. Staff seconds include a reset per run, scanning every package, reviewing each flagged package and wrapping each repack.

For s flags, the s + 1 runs require s(s + 1) reviews and half as many repacks. Across M = (k + 1)(2k + 1) possible flag pairs, summing gives M(3k + 2)/2 runs and Mk(4k + 3)/3 repacks. Each run scans 3k packages. Summing these polynomials over loads gives the fixed integer formulas.

The check independently extrapolates six tiny totals using finite differences. The model assumes constant task costs and measures total labor across all rehearsals.
