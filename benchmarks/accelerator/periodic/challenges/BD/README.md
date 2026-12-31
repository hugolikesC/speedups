# Copies surviving resets

Every output reads the previous state. Clearing a source before its copies are read corrupts both branches. Opposite copies can cancel in one sum and reinforce in another. The delay lines also test copies that start equal and later diverge.

In `relay`, every register resets during each period, yet two values survive by moving between register banks. In `masked`, cancellation erases the initial state even though each individual step reads earlier values. A full reset can discard preceding work only after it executes. The `erase` and `before` cases test whether the final reset has actually occurred.
