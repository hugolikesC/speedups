# Two exposures per camera cycle

The camera counts conveyor events once per second. Each arrival waits through its first second, even when the shutter closes immediately. A phase ends by assigning all pending events to a frame and clearing both pending counters.

For each phase, add arrivals to a running count and sum those counts to obtain event-seconds. Every complete cycle contributes two frames and the totals of both phases. The first exposure also takes the initial backlog. Add its recorded age plus the initial count times the busy phase length exactly once. The quiet exposure then leaves the same empty queue as every later cycle. Replay only the remaining seconds, preserving the last completed frame.

This calculation assumes the generator’s six fields and two exposures, with the second ending the cycle. At most 23 arrivals per second wait at most six seconds each. Including the initial counters, delay stays below 2⁵⁷ through 10¹⁵ seconds. Signed 64-bit arithmetic suffices before returning independent big integers. Work is linear in schedule length with constant extra space.
