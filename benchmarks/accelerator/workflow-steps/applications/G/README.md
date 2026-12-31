# Cinema lobby billboard rotations

A cinema chain checks how far its digital posters drift from a ten-second booking grid. Each state is one scheduled card. Its successor is the card played next. Its signed cost is the display time in milliseconds, including a fade at 25 frames per second, minus 10,000.

Each venue repeats a mixture of still posters and motion teasers. Festival programmes can run longer. Different entrance screens may show their own welcome cards, share a sponsor break and then join the regular rotation. Requests mix fresh starts with displays resuming partway through a programme.

After the requested plays, the answer identifies the next card and the cumulative drift. Positive values mean the display runs late. These synthetic schedules assume fixed durations without interruptions or live updates.

Run `python3 -IBS -bb check.py`. The literal player is for short walks. Large horizons are checked through generation alone.
