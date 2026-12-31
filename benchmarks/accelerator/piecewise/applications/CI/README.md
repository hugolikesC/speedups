# Counting shading samples across one display row

A headset renderer budgets work for a horizontal row of pixels. Pixel centers outside the circular lens mask receive no samples. Each visible pixel normally needs one. Near the gaze point the renderer assigns two or four samples, then increases that weight again inside the innermost circle. On either boundary the denser setting wins. The total counts shading samples.

For a circle centered at horizontal position C and vertical distance Y from the row, a pixel at x belongs if (x − C)² + Y² is at most the squared radius. The direct loop uses integer square roots to project these circles onto the row before visiting visible pixels.

The model uses one fixed gaze per row and omits lens distortion and changes during rendering. Tests include both gaze directions, partially masked circles, an empty row and extreme widths that exercise integer arithmetic.
