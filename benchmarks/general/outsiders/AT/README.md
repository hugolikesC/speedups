# Previewing a pin moving a slotted bar

This application uses the `viewport` operation of trial AT for a mechanical animation. A drive pin moves along 256 discrete track cells. It can travel freely inside a slot cut into a sliding bar. On reaching a wall, the pin pushes the bar just far enough to stay in the slot. The bar stays put when the pin reverses until it reaches the other wall. This model ignores inertia, deformation and friction dynamics.

The payload is `("viewport", left, width, pin_positions, panels)`. Width is 1 through 256 cells and the initial left edge is between 0 and 256 minus width. Each recorded byte gives the pin position for the next frame. Frame zero is the initial pose. Each panel asks for a tuple of frame numbers from zero through the recording length. The reply gives the half-open slot bounds for every requested pose, preserving panel order, frame order, duplicates and empty panels.

## Traffic

The original list workload follows changes in row selection. Here both recordings use integer cubic interpolation between mechanical keyframes, with gradual acceleration and deceleration and pauses at reversals. The seed varies the slot geometry, motion and requested poses.

- The ordinary storyboard shows five poses per stroke across a series of long pushes and returns. Neighboring panels share boundary poses. The editor can reorder panels and play individual panels backwards.
- The adverse inspection follows small alignment adjustments in a wider slot. The pin overshoots successive marks, backs off and eventually retraces the marks. The editor requests every frame around each reversal and the final pose of each adjustment. Small motions can leave the prior bar position relevant for many frames, and adjacent requests leave little motion to skip.

## Specialist

`special` accepts any valid offline payload for this operation. It sorts the distinct frame numbers, saves one pair of bounds per frame and restores the supplied order. Consecutive frames need only a single forward update.

For a longer gap, work backwards. A pin at position p clamps the left edge to the closed interval from p − width + 1 through p. Begin with the full legal range of left edges. If the next earlier interval overlaps the current one, composing the two clamps gives a clamp to their intersection. If the earlier interval lies wholly below the current interval, the remaining motion must finish at the current lower endpoint. The upper endpoint works symmetrically. Touching intervals also fix the result. Stop as soon as the result is fixed. Otherwise clamp the preceding known pose to the final intersection.

Each gap is scanned at most once. In the worst case the scan reaches the start of every gap. For E events through the last requested frame, D distinct frames, R requested positions and Q panels, expected work is O(E + D log(D+1) + R + Q). Additional storage is O(D) plus the returned panels. All indexing happens inside the call.

Run `python3 -B check.py /path/to/trial.py` with the AT module on Python 3.10 or later. The checks compare full ordered outputs and exact types against a separate simulation, including empty recordings, both track ends and all three-frame sequences over a small set of pin positions.
