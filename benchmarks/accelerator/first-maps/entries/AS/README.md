# Shelf labels for uniform carton packing

A warehouse prints a label for each proposed shelf assignment. Each ASCII byte record contains a shelf address, usable shelf dimensions in millimetres and the three outside dimensions of one carton. The fields are separated by single spaces. Shelf axes run across the shelf, front to back and vertically. Carton axes are length, width and height, abbreviated L, W and H.

For example, `A08-B37-L4 900x600x300 300x450x200` produces `A08-B37-L4 6 WHL`. Putting the 450 mm width across, the 200 mm height front to back and the 300 mm length vertically fits two by three by one. The order of the three letters tells the stocker how to turn the carton.

Every carton on a shelf must have the same orientation in a rectangular grid. All six rotations of the three axes are allowed. Dimensions are positive and usable space already excludes any required gaps. The first maximum in the order LWH, LHW, WLH, WHL, HLW, HWL wins ties. If every orientation gives zero, the label shows the address and HOLD. Mixed orientations could sometimes fit more.

## Input variety

The synthetic site has 32 aisles with 64 bays and four levels each. Consecutive addresses wrap around once at most for any batch of up to 8192, so two records in a generated batch cannot share an address. The seed selects a starting address, shelf dimensions and the assignment of 128 standard carton sizes. Independent batches may assign different cartons to the same address.

## First batch

`convert` parses the record and tries each rotation. `fast` works from the records it receives, with all dictionaries created inside the call. It processes identical records once and shares the label suffix across addresses when both dimension strings match. It also parses each distinct dimension triple once, even when paired with different sizes.

For a new pair, each shelf axis can take any of three carton sides. Nine integer divisions give all the available counts along one axis. Each rotation multiplies three of those counts, using every shelf axis and every carton side exactly once. The first maximum gives the same tie rule as the direct loop.

For distinct records the label dictionary already has the requested order. With duplicates a final lookup for each original record restores order and multiplicity. Storage grows with distinct records and dimensions plus the output tuple. Splitting keys, hashing and allocating dictionaries can outweigh the saved divisions on a small batch or a list of unusual sizes.
