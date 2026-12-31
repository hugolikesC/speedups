# Trim guides for a tiled panorama

A print application lays a wide image across sheets. The operator turns alternate sheets through 180 degrees so each join pairs matching printer margins. Coordinates use tenths of a millimetre along the image. Each sheet has a physical left edge, a left trim guide, a width, two unprintable margins and a bleed allowance on each side.

One step marks the current right cut, swaps the margins and places the next sheet with its left cut on that mark. The two printable regions overlap by twice the bleed.

Each guide advances by the width less both margins and both bleeds. The margins repeat after two steps. Coordinates and transformation coefficients therefore grow at most linearly, staying below 80 bits through 10¹⁵ steps.

The model ignores paper distortion and vertical alignment. Run `python3 -IBS -bb check.py` for syntax and geometry checks.
