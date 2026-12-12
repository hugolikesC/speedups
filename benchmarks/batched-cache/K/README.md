# Catalog colors and sound sample durations

`cases(seed)` builds two small media libraries in memory using Python's seeded random number generator. Each application supplies a pure lookup function and a list of request batches in display order. Every ID names one immutable file for the entire run. Names look like paths but no files are opened. An unknown ID returns `None`.

## k-catalog-swatch

A catalog needs a placeholder color for each product card. Seven departments each have twelve styles with three to six variants per style. Most variants share an image and some styles offer a second color. The browser shows up to twenty cards at a time and scrolls by fourteen. Shared images can recur both within a screen and across screens.

The fixtures are binary RGB Netpbm thumbnails with a rectangular foreground and a light background. The evaluator averages the encoded samples in each channel, rounds ties up and returns a hexadecimal CSS color. This gives a simple display swatch. It omits color management, transparency and image resizing.

## k-click-duration

An editor browses eight collections of short PCM clicks. Each contains 170 to 250 different takes. The browser shows thirty files per page, then revisits a shortlist of six to sixteen takes from that collection. Most IDs appear only once, and reading a duration requires little work. This leaves few opportunities to recover the cost of tracking earlier requests.

The WAV files vary in sample rate, channel count, sample width and frame count. Some include a padded ancillary chunk. The evaluator finds the audio data and returns its duration in whole milliseconds, rounding ties up. It assumes the generated PCM layout and does no playback or general-purpose file validation.

## Check

Use Python 3.10 or newer with the standard library.

~~~sh
python3 -B check.py
~~~

The checks regenerate the requests, accumulate RGB values pixel by pixel and read WAV headers and frames with Python's `wave` module. They verify the output types and values in both request orders and cover rounding ties.
