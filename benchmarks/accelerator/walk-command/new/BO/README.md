# Previewing an elevator display

A designer scrubs through elevator animations to check which cue appears next and how far playback has drifted from a one-second budget per cue. Clips run at 25 frames per second. Each departure adds the finished clip's duration minus one second in microseconds. An early change gives a negative value.

Each preset has one destination. Closing the doors leads into a moving floor number. Rides from the same direction share their remaining floor changes. Passing the lobby and slowing for arrival take extra frames. At the landing, the display cycles through directory pages or restarts a demonstration ride. The smallest catalogues contain only landing pages.

Preview sessions often revisit one preset and favour its usual boarding floor. Changing the horizon leaves all starting cues intact. The synthetic clips model display timing. Passenger calls, real travel times and dispatch decisions are outside this preview.
