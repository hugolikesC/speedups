# Playback time for a cue audition queue

A sound editor marks a recording into equal blocks and wants to hear every
possible contiguous selection before choosing a cue. How long will the queue
play? The project preset specifies the block duration and a short silent
lead-in before each audition, both in integer milliseconds.

The outer position is the last block of a window. The first block can be
any position from zero through that last block, so single-block windows
count. A window includes both endpoints. Its playback time is the number
of blocks times the grid spacing, plus one lead-in. An empty recording
produces an empty queue.

The answer counts overlapping audio each time it plays. It assumes normal
playback speed and excludes seeking, user pauses and rendering delays.
Only timing metadata is needed.
