# Warehouse staffing balance in four passes

The specialist assumes CR's fixed expression and reads the first four tables
in this field order. It skips expression parsing.

* Waves contain tours, aisles, stops and units.
* Layouts contain approach, bays, pitch and connector.
* Rates contain pace, first, extra and handoff.
* Rosters contain pickers, shift, breaks and setup.

Each roster contributes 600 times pickers times shift minutes remaining
after breaks and setup. Multiply that sum by the numbers of waves, layouts
and rates.

Each tour travels twice the approach minus one connector, plus the aisle
count times the sum of bay run and connector. Compute bay run as bays times
pitch within each layout. Sum tours and tour-weighted aisles across waves
to combine with these layout sums. Multiply total distance by summed pace.

Charge first per stop, extra per remaining unit and handoff per tour.
These charges repeat for every layout. Subtract travel and handling across
all rosters from capacity. Any trailing tables repeat the balance by their
row counts.
