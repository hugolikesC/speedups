# Counting stairway labor with two separators

Number flights f and treads r from one. Each tread splits n − 1 units into three runs of lengths u = r − 1, v = f − r and n − f.

Marking i units in the first run and j in the second gives C(n + 1, i + j + 2) choices across all treads. The chosen positions in order identify i marks, a separator, j marks and another separator.

Each tread requires w = 2u + v + 2 slabs, (u + 1)w risers and C(w, 2) sideways moves. Expanding z² as 2C(z, 2) + z gives respective coefficients (2, 3, 0), (2, 7, 5) and (1, 7, 7) for zero, one and two marks.

Three binomial coefficients suffice for any nonnegative flight count. The exact person-second total assumes uniform rates and one slab per trip. Only integer sizes grow with n.
