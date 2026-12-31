# Warehouse route planning

Each planning wave shuffles four independent jobs. Dispatch estimates transfer time in seconds by matching loads and legs on route number. Each load lists trips and counts of full and empty totes per trip. A leg charges a fixed travel time and separate handling times per full and empty tote.

An aisle survey totals seconds for every increasing triple of bays. A cart approaches empty, collects at the middle bay and carries the load to the last bay. Each trip incurs one handling charge.

A patrol follows a repeating schedule of straight segments and quarter turns. Each segment updates position and odometer in decimetres before the heading changes. A conveyor forecast reports destination and elapsed seconds after a requested number of transfers, including any feeder before the main circuit.

The synthetic plans assume fixed transfer times, unobstructed paths and no competing traffic.
