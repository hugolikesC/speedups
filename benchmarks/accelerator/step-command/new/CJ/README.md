# Volunteer duty and hall occupancy

A community hall repeats five activity blocks. One tick covers a block of 15 to 55 minutes. An integer booking code selects the attendance profile, timing and volunteer teams.

The first four fields count volunteers at welcome, volunteers on the floor, the relief team outside and visitors inside. The last two fields accumulate volunteer duty minutes and total person-minutes inside. Both include a fifteen-minute setup by the previous duty pair before visitors arrived.

Each block adds to both totals using its opening headcounts. At handover, visitors enter or leave according to the bookings. The relief team takes the welcome desk, the desk team moves to the floor and the floor team goes outside.

Visitor changes sum to zero per programme. Teams return to their starting positions after three blocks. Neither total affects headcounts, so composed coefficients grow at most linearly. At most 49 people occupy the hall. The calculation assumes fixed attendance within each block and constant team sizes.
