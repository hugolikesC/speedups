# Carton shelf labels for a packing line

A packing line numbers units from zero before splitting them among scanner lanes. Six consecutive units go into one carton. Each carton occupies one slot in a rack with four shelves and twelve slots per shelf. The packing crew fills shelves A and C from left to right and shelves B and D from right to left. Slot numbers always increase from left to right.

Each scan needs the label of the destination slot. Rack numbers start at one and use at least three digits. Unit 71 finishes the last carton on shelf A at R001-A12. Unit 72 starts the first carton on shelf B at R001-B12. Unit 288 begins the next rack at R002-A01. The model assumes full cartons, fixed rack dimensions and no gaps in the underlying sequence. A batch may omit units, repeat scans or present them out of order.

The synthetic scanner sees every first through eighth unit depending on the lane count. Its starting serial is the seed multiplied by 997 modulo two to the power of 30. This odd multiplier gives distinct starts over the allowed seeds. A positive stride gives distinct serials without wrapping. The largest possible final serial is at most 2**30 - 1 + 8 * 8191, below the input limit of one trillion.

## First batch

The scalar conversion finds the carton, rack, shelf and physical slot. The batch path skips setup for at most six scans. Otherwise it divides serials by six as they arrive and caches labels by carton for this call. Distinct units in one carton share a label even if every input is unique. Rack prefixes and the 48 possible shelf suffixes are formatted only when first encountered. A carton determines both parts, so this sharing preserves the label at every position.

For n scans and c distinct cartons, the batch path performs n divisions and at most c label assemblies. It uses space for the result, c cached labels, the observed rack prefixes and 48 suffix slots. Short batches and scans spread across unrelated racks can leave too little reuse to justify the tables and lookups.
