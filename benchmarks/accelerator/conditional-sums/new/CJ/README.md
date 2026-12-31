# Pixel coverage during a stepped screen pan

A compositor keeps one viewport of background pixels at the original alignment. Each animation frame can shift that image horizontally and vertically. The calculation estimates the total number of pixels that must come from outside the cached image. It subtracts the area still covered from the full screen area at every frame.

Frame numbers start at zero. Each axis follows a separate parabolic timing curve. A positive curve value activates the first offset. Reaching a higher threshold adds a second offset, including an exact tie. Screen resolution, timing windows, pixel grid and thresholds vary by seed.

The model assumes whole-pixel translations, no rotation and no cache updates between frames. It measures pixel demand. Actual drawing time depends on the renderer.

Run `python3 -IBS -bb check.py` for syntax checks and independent totals from exposed strips with overlapping corners counted once.
