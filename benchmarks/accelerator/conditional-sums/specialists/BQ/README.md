# Counting street lighting watt-slots

For a nonempty generated day, center the slots at noon with `y = 2*x - (n-1)`. Both solar tests use `y*y - (n-1)**2 + c`. Count the central interval outside darkness and the nested interval with lamps off. Darkness includes equality, so subtract one before taking the first integer square root. The second root includes equality. Both radii are below n. An interval of radius r contains r+1 slots when r and n−1 share parity, otherwise r.

Charge full power in darkness and twilight power between the intervals. Quiet midpoints lie within one sixth of a day of midnight. Their integer daylight score is below `5*n*n/9`, hence at most `58*n*n//100`. Every quiet slot therefore earns the street lamp reduction. The quiet quadratic's integer roots enclose normal hours, including both endpoints.

Three exact square roots suffice. Wider quiet windows could require explicit intersections.

Run `python3 -IBS -bb check.py PATH_TO_WORKLOAD_PY`.
