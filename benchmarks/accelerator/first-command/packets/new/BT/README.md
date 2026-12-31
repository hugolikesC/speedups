# Planning paper bands for grocery packs

A packing supervisor reviews four jobs together. The order register lists cartons, packs per carton and extra packs. Matching stock codes supply width, depth and glued overlap. Each pack uses its perimeter plus that overlap in millimetres of paper.

For sample trays the planner counts each rectangular arrangement of square cells once, including squares. Rotating a tray needs no second prototype. Each copy takes one band around its outside edge.

The line forecast moves packs through one to three buffers simultaneously each minute. A repeating feed schedule draws from unwrapped stock. Finished packs accumulate as the last buffer empties. The model assumes enough stock and no jams.

Each cutter trims optional leader pieces before repeating its assigned pack mix. Queries return the next cutter position and total millimetres fed. The generator shuffles each group of four jobs independently and keeps the requested prefix.
