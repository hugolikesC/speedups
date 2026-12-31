# Pallet shuttle on an overhead crane

One tick completes one move along a single axis. The crane lifts a pallet, moves the bridge and trolley in turn, then lowers and releases the pallet. It raises the empty frame, returns along the other two sides of the rectangle and lowers the frame to attach the next pallet.

The eight fields give bridge position, trolley position and hook height in centimetres, suspended mass in kilograms, three cumulative mass distances in kilogram-centimetres in the same axis order, and kilograms delivered. Each move charges its axis the absolute distance times the mass at departure. Delivery credits that mass less the frame.

The first pallet has a measured mass. Later trips use a planned mass. Positions repeat after eight moves and subsequent trips add fixed totals, so composed offsets grow at most linearly. These usage estimates omit acceleration, waiting time and motor efficiency.
