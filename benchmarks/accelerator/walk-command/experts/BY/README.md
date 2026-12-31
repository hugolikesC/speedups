# Counting stencil carriage moves

Each punch program numbers its stops consecutively. The punching route and the registration path both jump back to the datum. A service restart jumps to the last registration mark, one move from the datum. The solver relies on this numbering and these destinations.

A backward pass stores each consecutive run’s exclusive end and remaining departure cost at every stop. Subtracting two suffix sums prices a partial run. Crossing its end consumes the last departure too. A restart that stops exactly on the shared mark leaves that mark’s cost for the next move.

At the datum, division gives whole laps and a final prefix. Two partial runs and one mark fit in signed 64 bits. Each answer has independent big integer storage for the lap product and final sum.

Work and space are linear in stops plus requests. Zero-step batches skip indexing.
