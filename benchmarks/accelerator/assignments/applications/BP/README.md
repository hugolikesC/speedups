# Playback markers for a concert video

An editor previews a 24 fps clip on a 60 Hz screen. Each source frame lasts two or three refreshes, alternating to give five refreshes per pair. Each tick advances one frame. The starting frame, clip origins and first hold length vary by seed.

The screen interval starts at screen_in and ends just before screen_out. The next frame starts at the old end and finishes five refreshes after the old start. Both boundaries move simultaneously.

On a 48 kHz audio timeline, cue_sample marks the displayed frame end. Each refresh adds 800 sample frames. The ideal_sample marker advances by 2,000 per source frame. A positive offset means the screen marker is late.

Every two ticks both markers advance by 4,000. The offset stays within 400 sample frames. Through 10¹⁵ ticks, affine coefficients and offsets need at most 61 magnitude bits. Rates are exact, with no dropped frames or clock drift.
