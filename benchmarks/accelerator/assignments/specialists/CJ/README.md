# Ferry mileage by round trip

A crossing adds the outgoing channel length to the shift total and subtracts it from the weekly balance. Both quantities are in metres. The ferry then swaps the two channel lengths so the next departure uses the other channel.

Two crossings restore the original order and cover the sum of both lengths. Multiplying that sum by the number of complete pairs gives the distance for the even part of the schedule. An odd final crossing adds the original outgoing length and leaves the channels swapped. Applying the distance once preserves the sum of the two counters.

The shortcut uses one multiplication and a fixed number of integer operations and temporary values. With starting magnitudes through one million and at most 10¹⁵ crossings, each counter needs at most 70 magnitude bits. Python integers handle signed inputs and negative balances exactly.

This assumes fixed channels and uninterrupted accounting. The checker independently composes the step on four basis vectors by repeated squaring and verifies short walks against the literal loop.
