# Kitchen tray storage options

A catering equipment depot wants to know how many ways staff can put away
one tray. Each choice identifies a physical tray and one free rack slot.
The slot opening must exceed the outside width of the tray by at least one
millimetre. Equal widths leave no sliding clearance.

Each tray lot records width in millimetres, full stacks, trays per stack
and loose trays. Each rack records clear opening in millimetres, levels,
columns and occupied slots. Identical lots and racks represent separate
stock. The query counts every compatible pair, so it cannot tell staff how
many trays they can store simultaneously.

The synthetic inventory mixes a standard size with an assorted size in
each pair of records. Wide trays have fewer options. All trays share a
depth and height class. The model ignores weight limits and travel distance.
