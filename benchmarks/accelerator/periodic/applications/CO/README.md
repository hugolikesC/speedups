# Measuring subtitle timing across repeated frame holds

One simulation tick presents one video frame. A 24 fps video on a 60 Hz display alternates two and three refreshes per frame. Other profiles use 25 or 30 fps or faster displays.

The state records frame index, display refresh count, delayed subtitle timestamp and cumulative signed timing error. Both times use 90,000 clock ticks per second from a common origin, with no wraparound. Positive delay shifts subtitles later. At each frame start, add display time minus the current subtitle timestamp to the error. Then advance the frame, add its scheduled refresh count and derive the next subtitle timestamp from the new frame number and delay.

Each complete cadence advances both clocks equally, so frame errors repeat. The counters and cumulative error grow at most linearly. Opposing errors can cancel. The model assumes fixed clock rates, uninterrupted playback and no dropped frames.
