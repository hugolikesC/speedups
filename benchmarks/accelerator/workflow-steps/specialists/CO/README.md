# Jumping between parcel sensors

Each sorter numbers its circuit consecutively, then numbers each feeder in travel order. A circuit ends with a return to its first sensor. Each feeder ends with a jump to an earlier track. The generator limits each sorter to 343 sensors.

For a batch, the specialist records cumulative charges and scans the tracks in number order. At a feeder ending just before position b and joining sensor t, subtract b−t from the proposed endpoint. Add the difference between the charge prefixes at b and t to compensate for the skipped numbering. Earlier tracks already have their own adjustments, so these corrections accumulate back to the circuit.

Once a parcel reaches the circuit, division gives complete laps and a final offset. Earlier stops need only the corrections for merges already crossed. Sparse requests follow individual tracks until a complete lap can be skipped.

The batch uses linear time and space under these size and numbering assumptions.
