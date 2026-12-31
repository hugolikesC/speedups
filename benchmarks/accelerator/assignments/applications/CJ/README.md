# River ferry mileage by crossing

A ferry follows different marked channels in each direction. One crossing is one step. The state holds the next crossing length, the opposite crossing length, the distance already sailed this shift and the remaining weekly mileage allowance. All four quantities are whole metres.

The log adds the outgoing distance to the shift total and deducts it from the weekly balance. Swapping the two route lengths then prepares the return crossing. A negative balance reports how far the schedule exceeds the allowance.

Each complete pair of crossings uses each channel once. An odd final crossing uses the original outgoing channel. These counts give an independent check and bound every coefficient of the repeated transformation by 500 trillion through 10¹⁵ crossings. Each length is at most 3,925 metres, so each result fits within 62 magnitude bits.

The forecast assumes fixed channels and no shift or weekly resets.
