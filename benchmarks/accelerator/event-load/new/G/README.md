# Power demand at a scooter depot

A van returns four to eleven scooters, unloading one every two minutes. Each scooter takes the first available charging socket. Between eight and sixteen sockets serve the depot, with a short turnaround after each use. Longer pauses between vans can leave the depot idle.

A positive record covers the entire charging session at the socket rating. For a full session, a second record subtracts two thirds of that rating during the final minutes. Short top-ups use one record. A single remaining record also represents a top-up. The combined demand stays nonnegative.

Ticks sample the period from the first connection to the last disconnection at equal intervals. Each histogram row gives the number of ticks at a particular total wattage. Coarse samples can miss brief changes. Ratings and durations are synthetic. The model ignores temperature, battery condition and shared power limits.
