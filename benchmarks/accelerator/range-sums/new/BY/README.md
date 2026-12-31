# Rotating a tiered display wall

A stage designer compares triangular arrangements of identical display tiles. The wall rotates in its own plane around a pivot above the top tile. The model gives the tiles’ combined moment of inertia about that pivot in grams times square millimetres.

Tier zero holds one tile. Each successive tier adds one, keeping the row centred. To find a tile’s horizontal offset, subtract the tier number from twice the column number and multiply by half the centre spacing. Its vertical distance equals the top clearance plus the tier number times the vertical spacing. Both indices start at zero. Each tile contributes its mass times the sum of the two squared distances.

The seed varies spacing, clearance and tile mass. The estimate concentrates each tile’s mass at its centre and excludes the frame, wiring and drive assembly.
