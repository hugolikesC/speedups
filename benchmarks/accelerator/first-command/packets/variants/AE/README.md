# Ice rink reservations

For jobs with up to three session change queries, the solver skips the rotation prefix table. It follows extra sessions individually, then sums fees between the two cycle positions, subtracting if the end precedes the start. Only a wrap needs a lap total. Larger groups share a prefix table. Three is an unmeasured cutoff. Slicing can cost more on long rotations.

The other jobs use consecutive tariff codes, the symmetry of four gaps around three ordered endpoints, and conservation of bookings over a periodic schedule. These shortcuts assume the generated rink schema.

Run `python3 -IBS -bb check.py path/to/workload.py`.
