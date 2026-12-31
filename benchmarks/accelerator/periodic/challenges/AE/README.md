# Reset, copy and scale in the right order

A constant row overwrites its field even when every coefficient and the offset are zero. A later copy must see that reset. Copies within one step all read the old state, including when another row replaces their source. Scaling also multiplies any offsets inherited from earlier steps.

The cases preserve a live rotation, pass old values into a running total and place a reset across a period boundary. Three stop partway through a period. The checks compare eight independently derived answers with literal simulation and demonstrate failures from writing through, skipping resets and dropping partial periods.
