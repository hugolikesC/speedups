# Walking from one stadium gate to assigned seats

A gate at one end of a straight concourse serves adjacent seating sections. Each section has a triangular block beside its aisle. The front row has two seats and each row behind it adds one. The model uses the same size parameter for the number of sections and the number of rows per section.

One spectator walks to each seat. The first seat in the front row of the nearest section sets the base distance. Add the distance along the concourse to the section, up the aisle to the row and across the row to the seat. The seed selects all four measurements in centimetres.

The result is the combined walking distance in centimetres. The model ignores congestion, empty seats and alternative entrances. Large sizes test arithmetic scaling beyond realistic stadium dimensions.
