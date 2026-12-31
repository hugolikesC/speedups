# Equal loads separated in time

All eight cases contain disjoint half-open intervals of equal weight. Durations accumulate across gaps, regardless of input order. In islands, visits lasting four, three and two ticks give nine ticks at load six and seven idle. In residue, five of eleven ticks at seven drop to three. A separate visit adds three more ticks at that level.

Relay has touching intervals with no idle time. Notches combines exact cancellation with a partial offset. Crossing carries a negative adjustment through gaps. Pulses and onegap distinguish four occupied ticks from a single idle tick on very long timelines. Train interleaves four logs with 128 visits.

The checker independently sums active weights on each span between endpoints. It verifies the signed integral and also reconstructs every tick on short timelines.
