# One pass per table for frame shipping

This specialist assumes the fixed orders, kits and routes comprehension. Orders contain width, height, depth and quantity. Kits specify rim and face thickness, materials and labour. Routes supply pickup, handling, volume rate and frequency. Every combination qualifies.

Sum each route charge multiplied by its own frequency. Pickup applies once per order and kit. Handling applies to every frame and kit. Packing costs apply to every frame and use the sum of route frequencies.

For rim thickness r, the padded footprint is width times height plus 2r times their sum plus 4r². Accumulate the quantity-weighted sums of three order values, namely one, the sum of width and height, and their product. Accumulate the same three with depth included. These six totals let each kit price the full order mix by adding twice its face thickness to the depth.

Fixed cents scale by one million to match the volume contribution. Signed quantities and cancellations remain exact. Work is linear in total rows, with a constant number of integer accumulators.
