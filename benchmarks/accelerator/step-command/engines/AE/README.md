# Exact scheduled updates with two matrix buffers

For up to 32 ticks the engine applies the supplied rows directly. Longer runs compose each next step on the left, producing the map for one complete period. Squaring doubles the period count represented by a map. Applying the powers selected by the quotient advances exactly the requested complete periods. A final prefix handles remaining ticks in schedule order.

A shared calculation treats a state as a single column and an affine map as several columns. The last column receives the translation. Separate destination buffers preserve simultaneous reads. Zero terms are skipped, unit factors use addition or subtraction, and one temporary integer holds successive products.

Completed entries and fields must fit within 4096 bits. Products may cancel, so the check follows accumulation. At most 17 contributions of up to 8192 bits keep temporary sums within 8197 bits.

Dense compositions cost cubic work in the field count. Storage is quadratic, with only logarithmically many squarings and no retained plan.
