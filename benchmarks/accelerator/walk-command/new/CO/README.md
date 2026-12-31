# Scoring caption layout in looping videos

An editor previews captions from a bookmark or a word reached by seeking. A state identifies the next word. Each step fills one monospaced line greedily, counting spaces and punctuation. A pause or speaker change forces a break. Different starting words can lead to the same next line. The last line returns to the start of that clip.

The score adds squared unused columns. A phrase ending gets one quarter of this penalty rounded down. Leaving one word alone for the next line adds 64 points. Lower totals indicate tighter wrapping for previews of equal length.

Clips vary in length and use widths from 28 to 42 columns. Synthetic transcripts favor short words. Queries cluster around nearby phrases. The model ignores reading speed, font metrics and timing. Generation advances a shared right edge within each phrase. Direct evaluation suits short previews.
