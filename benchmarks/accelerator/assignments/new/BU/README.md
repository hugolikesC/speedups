# Recording pick locations along one warehouse aisle

A picker collects the same five items for each kit. Number the five storage bays from the aisle entrance. The route visits the first, third and fifth bays on the outward trip, then the fourth and second on the return.

The log holds the last position in centimetres, the sum of recorded positions, the pick count and the next five signed moves in centimetres. One tick moves to the next bay, records its position and rotates the moves. The sum and count let a planner recover the mean pick location.

Each circuit returns to its starting position, so the recorded sum grows linearly. Even with arbitrary moves, each move contributes to at most t(t + 1)/2 position terms over t ticks. Every transformation coefficient therefore fits in 99 magnitude bits through 10¹⁵ ticks. The model assumes fixed bay assignments, one pick per stop and uninterrupted repetition.
