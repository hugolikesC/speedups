# Cart previews from pairs of phases

The preview begins halfway along a horizontal straight at peak speed. Accelerating from rest for duration h at rate a covers a times h squared in half millimetres. Braking from speed ah to rest covers the same distance. The constant terms in the two acceleration updates therefore give the two half-side lengths. The vertical coordinate update also gives the turn direction.

Every pair of phases starting at an even index covers one horizontal and one vertical half-side. Multiplication gives the odometer increase for all complete pairs. An odd final phase adds the distance to the next corner and leaves the cart stationary.

The phase within the eight-step lap determines the coordinate offsets and final speed. This takes a fixed number of integer operations. It relies on the specified starting speed, paired acceleration and braking, and rectangular route. Arbitrary schedules require another method.
