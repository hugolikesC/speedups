# Storage for nested image proofs

A layout editor keeps the original thumbnail and every padded version for undo. Each step puts an eight-pixel margin on both sides and a twelve-pixel margin above and below the current image. The state records the latest width and height in pixels, its area in pixels and the bytes retained across all versions.

Two horizontal strips add 24 times the old width. Two vertical strips add 16 times the old height. The four corners add another 384 pixels. The simultaneous assignment uses the old dimensions. The next line charges four bytes per pixel of the new image.

Dimensions grow linearly, area quadratically and total storage cubically. Through a quadrillion steps the nonnegative coefficients and generated results stay below 2 to the power 161. This is a storage calculation only. It assumes uncompressed RGBA copies and excludes metadata, row padding and buffer sharing.
