# Calibration paths by hall

This specialist fixes AM’s five tables, four join edges and hall column. Each catalogue gives a count and gain sum per model. A device adds that count and its own gain times the model sum to its bank or bus. Every physical device and setting contributes, including duplicates.

For a block, any microphone choice in its bank can pair with any speaker choice on its bus. Counts multiply. Distributivity gives the product of both gain sums, scaled by the block gain. Only a zero count excludes a block.

The loop reuses the previous factors after checking both wiring keys. It saves a subtotal on each hall change and reloads it if the hall returns. Shuffling can remove this reuse. Dictionaries grow with distinct keys, and the final hall labels require sorting. Other schemas need different loops.
