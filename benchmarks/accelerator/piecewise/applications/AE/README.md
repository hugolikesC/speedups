# Texture reads along a game viewport row

A renderer spends more samples near the player's focus. Each pixel center inside the inner circle gets four shading samples. The surrounding ring gets two and the rest of the row gets one. Both circles include their boundaries.

Every shading sample reads each material map once. A spotlight covers a separate disk on the screen. Inside it, the renderer also reads a square filter of four, nine or sixteen shadow map values per sample. Light intensity reaches zero at the rim, so that boundary receives no extra reads.

The seed sets the horizontal centers, map count and filter size. Vertical offsets and radii scale with row width. Squared distance gives three integer quadratic tests. The total counts logical texture reads. It excludes caching, early depth rejection and other graphics work. All samples within a pixel use its center for classification. Very wide rows exercise arithmetic limits.
