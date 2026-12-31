# Storage for comparing nested image crops

A photo editor prepares a comparison sheet for each pair of distinct square crops around the same central pixel. With n radii available, the larger crop has radius i from zero through n−1. The smaller radius j ranges from zero through i−1. Fewer than two radii produce no sheets.

Each sheet places both crops side by side at native resolution with a fixed gutter. The larger square determines the height of 2i+1 pixels. The smaller adds 2j+1 columns. The blank pixels above and below it occupy storage too.

The seed selects a gutter width in pixels and RGB or RGBA with one or two bytes per channel. The sum gives raw bytes across all sheets. It excludes headers, row padding and compression. Large radii model storage arithmetic only. No image buffers are allocated.
