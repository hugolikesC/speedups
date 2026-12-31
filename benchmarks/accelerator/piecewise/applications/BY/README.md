# Paying a packing crew above production targets

A seasonal packing run adds one trained worker per shift while the available cartons per worker fall by one. Shift zero starts with four to eleven workers. The last shift assigns five to thirteen cartons per worker. Multiplying the two counts gives a concave quadratic, so production can rise through a target and later fall below it.

Every worker earns a fixed shift wage in cents. Exceeding the regular quota earns one award for the team. Reaching the stretch target adds a bonus for every worker. The total covers all shifts and counts the team award once per qualifying shift.

The generator locates peak output at an integer shift. It rounds the regular quota down from 70–82 percent of peak and the stretch target up from 91–97 percent. The model assumes every assigned carton is packed. Very long runs exercise exact arithmetic beyond realistic staffing levels.
