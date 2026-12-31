# Advancing alternating block faces

The drawing records a left edge x, a current face width a, the following
width b and a joint width g, all in millimetres. Consider the doubled
centre coordinate 2x + a. One step moves the left edge by a + g and
exchanges the widths. The new doubled centre is 2x + 2a + 2g + b.
Its increase is a + b + 2g, which stays constant when the widths swap.

Every pair of steps restores the original widths and increases the left
edge by exactly that constant. Multiply it by the number of complete pairs.
For an odd step count, add the initial face and one joint before returning
the exchanged widths.

The derivation covers equal widths, negative entries and zero net movement.
It requires strict alternation and an unchanged joint throughout. The
shortcut uses a constant number of integer operations and temporary values.
With inputs bounded by one million and at most 10¹⁵ steps, even the largest
offset has fewer than 72 magnitude bits.
