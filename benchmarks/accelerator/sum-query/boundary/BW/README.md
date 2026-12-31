# Station lounge seats for guided parties

A station planner compares exclusive seating bays for groups travelling with a guide. Requests name a corridor, the number of travellers, a desk and a receipt. The guide needs one additional seat. Each bay records its capacity, area, row and position.

Flexible tickets allow any listed departure on the same corridor. Departures give the corridor, minutes until boarding, walking minutes and platform. Everyone is ready now. A group leaves the lounge in time to walk to its platform.

For each feasible assignment, every unused seat in the bay stays blocked throughout the wait. The result sums those idle seat-minutes over all alternatives. Each option is assessed independently, so the same party or bay can contribute more than once.

The synthetic catalogue favours busy corridors and common bay sizes. It assumes every bay is initially free and ignores delays.
