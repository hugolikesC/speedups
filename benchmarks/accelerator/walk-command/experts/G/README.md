# Timing drift on cinema billboards

A cinema stores up to 120 rotating cards, five sponsor cards and four welcome sequences of up to four cards each. A path uses at most one welcome, so it visits at most 129 distinct cards.

For sparse requests, the solver records each path until completion or the first repeat. All 141 possible cards occupy consecutive positions, so the low byte of each ID distinguishes cards within a venue.

When the estimated walk exceeds the playlist size, a backward pass records each run’s end and remaining drift. Cards advance by one within runs. A jump inside the same run restarts the rotation. Suffix differences give partial costs, and multiplying by the number of full rotations accounts for all other plays.

Large products use exact big integers. Time and space are linear in cards plus requests under these layout bounds.
