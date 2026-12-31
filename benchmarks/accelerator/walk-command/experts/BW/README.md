# Forecasting maintenance visits by circuit position

Each crew has at most 200 appointments plus three leftover visits. A catch-up list reaches a regular circuit in at most seven departures. These bounds allow a fixed discovery stack and 32-bit signed route totals even at one million units per visit.

On first demand, follow successors to a known appointment or a repeat. Record each circuit in visit order with the balance before each departure. Walk backward over the backlog, subtracting its costs from the entry balance. This adjusted starting balance lets one subtraction account for outstanding work.

Once a forecast reaches the circuit, divide the advanced position by circuit length. The remainder identifies the next visit. Multiply completed laps by their balance and add the prefix difference. A magnitude check selects wide arithmetic when needed. Shorter forecasts walk at most six edges.

Work and storage are linear in appointments plus requests.
