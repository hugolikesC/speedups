# Counting cake and carton choices by size

Only finished height and interior depth determine clearance. The solver subtracts rejects or damage from each lot before adding its usable piece count to the corresponding size. Two small lists use millimetres directly as indices. This avoids a size conversion on every row.

The bakery stocks cakes from 50 through 90 mm and cartons from 55 through 95 mm, both in 5 mm increments. Visiting lids in increasing order adds one newly eligible cake size per step. At depth 70 mm, for example, the running count includes cakes through 65 mm. Equal heights are excluded. Multiplying by the number of sound cartons at that depth counts every permitted pairing exactly once.

Each table takes one pass, followed by nine products. Storage stays fixed for this catalogue. Other size grids require different bounds and spacing. The result counts alternatives without allocating inventory to orders.
