# Stopping distance across model railway trials

A simulator totals the millimetres travelled after a stop signal. Each speed notch adds twice the scale in millimetres per tick. At notch u the train coasts through a fixed controller lag and a programmed delay. Braking then reduces speed uniformly by one notch per tick until the train stops.

The simulator tests every whole delay from zero through the braking duration of u ticks. The braking distance is the area of a triangle, equal to the scale times u squared. Pairing complementary delays gives an average delay of half the braking duration.

The specialist evaluates a quartic in the number of notches. It starts at zero. Increasing the count from u minus one to u adds exactly twice the scale times u(u+1)(u+lag), the total for that notch. This idealized model excludes changes in traction and track gradient.
