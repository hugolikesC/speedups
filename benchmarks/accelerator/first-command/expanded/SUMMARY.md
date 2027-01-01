# A packet with eight operations

A garage offers two shelving systems. Each shelf consumes floor space, wall space and part of a weight allowance. A buyer asks how many orders fit. A different customer wants the total number of possible pairs of shelves across every order. Changing the weight of a choice from one to the product of the two counts answers the second question with the same calculation.

This is one of two additions to [Packet](RELEASE.md). The other compares [two schedules](../../lattice-sums/SUMMARY.md) and changes the charge according to which is ahead. Each takes a handful of integers. An answer might involve a million steps or billions of possible orders. How long should someone wait for that one number?

## Where the work goes

For a [grid](../../grid-totals/SUMMARY.md), a straight boundary of the allowed region gives the last possible height at each column. A single expression can describe this height over a long interval. When two limits exchange places, start another interval. Within each interval a sum of powers along a rounded line accounts for all the columns together.

The schedule comparison can use the same idea. At a given time one line describes how many lots have finished. Another describes how many lots are available for collection. Knowing which count is larger determines the price. If the counts rise at nearly the same rate, who leads could change every tick. Exact arithmetic can avoid following each change.

The two operations share [one routine](../../lattice-sums/quartic/native/RESULTS.md) for polynomials of degree four. Why four when the prices are only cubic? Adding cubic prices up a column gives a polynomial of degree four in its height. A familiar example is the sum of cubes, the square of a triangular number.

## A close choice

The [selection](../boundaries/RESULTS.md) considered 24 methods per operation. All passed the prepared checks. Only the first 72 inputs determined each choice. The next 72 put those choices in perspective. The selected grid method averaged 105 and 102 microseconds, with its nearest initial rival taking 0.98 and 1.05 times as long. For schedules the two were within one percent on both passes. The order of the top two matters little beside the cost of starting a new process.

## What a caller waits for

The [complete comparison](RESULTS.md) timed 8,064 fresh launches. For each operation it included a small Go program that ran the same arithmetic. The smaller program read only the numeric request. Packet also had to read which operation to perform and prepare for a possible second request. The Python controls started interpreters with empty or prepared bytecode directories.

Across 24 million-term schedules the Python shortcut took 3.94 to 7.07 times as long as Packet. Against ordinary loops the range was 19.67 to 22.64. On 24 large grids the Python shortcut took 3.77 to 7.07 times as long. Neither group established a consistent advantage over the smaller Go command.

## Choosing a program

Existing commands gave a mixed result. A single request took 12.56% longer in one pass and 0.93% less in the other. With 32 requests Packet 1.2 took 12.21% less time and then 8.98% more. One slow job can outweigh a majority of small wins across inputs. Both flagged slowdowns remain in the tables.

The earlier six commands still work in the new version. One input file can contain up to 128 requests, and the program delivers the answers in order. If a later request is invalid, no earlier answer is printed. This is useful when a caller needs every result before it can proceed. If a second request will arrive tomorrow, send the first one now.

The two passes reversed the order and used different Python versions on one Apple Silicon Mac. Files could remain in memory. The clock included reading requests and receiving answers but excluded installation, generating inputs and checking results. A running service, a different operating system or much larger inputs can shift the balance.
