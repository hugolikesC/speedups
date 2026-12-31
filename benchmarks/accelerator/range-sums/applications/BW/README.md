# Tool travel for a tiled stairway side panel

A rail-mounted tile setter covers the vertical panel beneath a straight stair flight. Each tile spans one tread run horizontally and one riser vertically, including its share of the joints. Starting at the low end, column zero holds one tile. Each successive column holds one more.

The tool returns to a feeder aligned with the lower left corner after every placement. It travels to the tile centre along two rails, reaches toward the panel, then retraces its path. The result is total axis travel in millimetres.

The first centre lies half a pitch from each edge. Its round trip costs one run, one rise and twice the reach. Each further column adds twice the run per trip. Each higher row adds twice the rise.

The model excludes cut tiles, obstacles, loading time and acceleration.
