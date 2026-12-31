# Counting orchard charges by tariff class

For lanes of at least three plots, the generated percentages place the access aisle inside the high-volume band and no farther than the gate. The band discriminant is the squared difference of its endpoints. Counting both endpoints and removing the aisle leaves exactly that difference in high-volume deliveries.

Start with truck transport on every carton. The yard condition compares squared horizontal distance with a positive integer. Subtract one before taking its integer square root to exclude ties. The generator keeps this radius inside the lane. On each side of the aisle, the smaller of the radius and the distance to the band edge counts high-volume cart deliveries. Apply the cart discount, then sum travel beyond the gate as an arithmetic progression.

Shorter nonempty lanes have only plot zero delivering. The calculation uses a fixed number of integer operations and relies on the generated geometry.
