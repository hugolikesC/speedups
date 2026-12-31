# Work in progress on a carton conveyor

A packing line advances every 15 seconds. Four fields count cartons at infeed, scanning, sealing and outfeed. Each interval adds occupancy times 15 to cumulative carton-seconds. Outfeed cartons then ship and all sections advance together. Two prescanned cartons enter sealing from a side line. The feeder swaps its two planned lot sizes after each delivery.

A snapshot follows a steady run and four variable deliveries. Main cartons spend four intervals on the belt and side cartons spend two. The checker counts batches by arrival time and verifies total flow.

After four advances the alternating lots determine every section. At most 44 cartons occupy the belt and 12 ship per tick. Each section carries one variable plus at most two fixed cartons. Thus each affine coefficient or offset grows by at most 60 per tick, staying below 2⁵⁶ through 10¹⁵ ticks. The line has no blockages or rejects.
