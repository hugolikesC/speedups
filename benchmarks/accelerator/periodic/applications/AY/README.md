# Tracking a moth’s trail in a pixel-art editor

A moth flies across a scrolling background. The editor needs its current position and the center of the trail sampled during playback. One tick is one frame. The six state fields hold horizontal and vertical position in sixteenths of a pixel, velocity in those units per frame, and the two running sums of frame positions. Dividing each sum by the number of displayed frames gives the corresponding mean coordinate.

Eight velocity offsets trace an ellipse around a steady horizontal cruise. The seed selects the position, direction, speed, flutter size and starting phase. Each frame adds the change between consecutive offsets to velocity, moves by that new velocity and records the endpoint. The starting position is unsampled.

The impulses sum to zero each wingbeat. Velocity stays bounded, position grows at most linearly and the sums grow at most quadratically. The model omits obstacles, screen boundaries and rounding to whole pixels.
