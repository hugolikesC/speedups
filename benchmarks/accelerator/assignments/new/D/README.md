# Aligning timestamps across recording files

A recorder splits a continuous session into files of fixed duration on
its own clock. All times are integer milliseconds relative to a shared
origin. A positive offset means the recorder is ahead. Drift is the
change in that offset per file.

Each step advances the raw end time and the offset. The previous corrected
end becomes the next start. Subtracting the new offset gives the corrected
end. The signed sum of end corrections and the file count support an
average correction report. Before any files arrive, both boundaries mark
the session start.

Over t additional files, offsets grow linearly. The sum of corrections
has a drift coefficient of `-t*(t+1)/2`. Every coefficient and translation
fits in 99 magnitude bits through 10¹⁵ files.

The model assumes no gaps, clock resets or rate changes. Run
`python3 -IBS -bb check.py` for the independent checks.
