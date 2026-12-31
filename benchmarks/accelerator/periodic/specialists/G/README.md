# Camera dolly endpoints in constant work

The dolly state contains two floor coordinates in micrometres and two velocities in micrometres per frame. A tick completes one linear velocity ramp. The four ramps last a, b, a and b frames, with velocity changes p, q, −p and −q on each axis.

Consider either axis with starting velocity v. The velocity halfway through a lap is m = v + p + q. The last ramp restores v. Each displacement equals the duration times the mean of the endpoint velocities. Adding the four gives (a + b)(v + m). Successive laps have identical displacements for any starting vector, including velocities unrelated to the conveyor.

Multiply by the number of whole laps. For one or two remaining cues, add their displacements directly. For three, go to the next lap boundary and subtract the fourth displacement, b(v + q/2). The schedule supplies the exact integer offset bq/2.

The calculation needs a fixed number of operations and integer slots. Integer widths grow with the horizon. Other ramp patterns require a separate derivation.

Run `python3 -IBS -bb check.py path/to/workload.py` with the dolly application.
