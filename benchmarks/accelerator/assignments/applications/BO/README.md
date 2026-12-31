# A delivery cart's cycle meter

A cart exchanges crates at two workshops and returns to the depot for another load. One tick covers the drive to the next stop and the exchange there. The first three fields give successive leg lengths in 100-metre blocks. The next three give crate counts in the same order. The final two hold cumulative metres and seconds after up to twelve initial circuits.

Each block takes 20 seconds. A stop takes 45 seconds plus 15 seconds per crate. Both schedules rotate together after the meters advance. This model assumes fixed orders, constant speed and no queues.

Every three ticks restore the schedules. Each leg contributes once per circuit, so both meters grow linearly. Each composed coefficient is at most 100 times the number of circuits started, or one for a copied field. The time offset adds 45 seconds per tick. Through 10¹⁵ ticks, matrix entries fit in 56 bits and both generated meter readings fit in 61 bits.
