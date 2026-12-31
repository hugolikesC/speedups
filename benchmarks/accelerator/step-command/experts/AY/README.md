# Computing a moth trail from four impulses

The input describes eight repeating frames. Each frame changes velocity, moves the sprite, then samples its position in sixteenths of a pixel. Work on each axis separately. Four frames reverse the velocity deviation from cruise, so the initial deviation is minus half the first four impulses' sum.

Let H be the displacement from that deviation over four frames. The deviation at frame four plus j is the negative of its value at j. The corresponding relative position is H minus the relative position at j. Four endpoint pairs therefore contribute 4H per complete beat. The same symmetry reduces any final partial beat to at most three explicit impulses.

The initial position contributes once per frame and cruise contributes a triangular sum. Only the horizontal cruise term can exceed signed 64 bits. Beyond 2²⁹ frames the solver uses an exact big integer product for it. Work is constant within the stated limits. The shortcut requires the generated phase symmetry, velocity bounds and sample order.
