# Long cycles across sixteen fields

Every case uses all sixteen fields. A change of coordinates hides rotations with periods 3, 5, 7 and 8. Their combined period is 840 ticks. Treating one returning component as a complete cycle gives a wrong answer.

The other schedules test signed wraps, an amplifying chain, a meter reading two moving positions and a swap between coupled banks. One sweep stops just before its final reflection. Another accumulates offsets even when its linear part returns to identity.

The widest result reaches 3,845 bits. The checker bounds intermediate products using absolute row sums and compares every simulated prefix with a separate formula.
