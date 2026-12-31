# Shared distance between bus departures

A corridor has several bus lines starting at one terminal. All follow the same trunk. Each successive line extends one more fixed distance and adds a fixed number of daily departures, possibly zero.

Pair each outbound departure with every departure on a different line, counting each pair once. Their shared distance is the shorter line's length. Multiplying this length by the two departure counts gives the contribution in metres summed across departure pairs. This measures scheduled route overlap. It ignores departure times, vehicle capacity and passenger loads.

The specialist first sums length times departure count over shorter lines. That quadratic summand gives a cubic subtotal. Multiplying by the longer line's departure count raises its degree to four. Summing in the binomial basis yields a polynomial of degree at most five with exact integer results. The independent check counts pairs using each road segment.
