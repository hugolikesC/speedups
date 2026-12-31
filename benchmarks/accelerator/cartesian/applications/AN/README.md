# Robot transfers between a tray and a stepped rack

Each table records n visits to fixture pockets. The four fields give two local horizontal coordinates, seat height and vertical approach clearance in micrometres. Pockets near side rails need extra clearance. A reload shifts all pockets together. The seed changes spacing, shelf rise, clearances and placement shifts.

The tray defines the horizontal axes. The rack turns 90 degrees counterclockwise about its center, placed 600 mm right and 80 mm forward of the tray center. The formula sums squared distances between every tray and rack approach point in square micrometres. Dividing by n² gives mean squared displacement for independent, equally likely visits. This model omits joint limits, obstacle avoidance and acceleration.
