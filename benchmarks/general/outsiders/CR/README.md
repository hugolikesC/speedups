# Reading a printed stripe across aligned exposures

This application uses target CR's `mesh` operation to extract a one-pixel-wide
profile from each of four grayscale images of the same printed sheet. A
registration pass has already located the center of the ink stripe on each
scan line. The profile reader gets these positions and the complete images.
Finding the stripe and aligning the exposures are outside the operation.

A job contains `("mesh", 2, 2, indices, frames)`. Each image is a row-major
array of 16-bit little-endian brightness values without padding. Pixel
number y times image width plus x selects column x on line y. The result
is one byte string per exposure, preserving both bytes of every selected
pixel in path order.

## Traffic

The images have 32 to 40 columns and 384 to 512 lines. Simulated exposure,
background gradient, lighting fluctuations and ink contrast affect the
pixel values. The ordinary print has a straight guide at a fixed column.
The adverse print wanders laterally by up to one pixel per line. Both use
the same path across exposures.

The original mesh example selects position fields from larger vertex
records in triangle order. Here the records are entire pixels, most of
the image is skipped and the requested order follows scan lines. A straight
path has constant spacing. A bend changes that spacing even though each
requested record is still the same size.

## Specialist and limits

The specialist verifies a proposed constant step against the entire index
tuple. It handles a contiguous range with one slice, a repeated index by
repeating its bytes, and other regular paths by slicing one byte lane at a
time into an interleaved buffer. For an irregular two-byte path it builds
one integer offset per byte and reuses an `itemgetter` across all exposures.
One-byte and wider records also have fallbacks.

For k pixels the regularity check can build a temporary tuple of k indices.
The irregular profile needs 2k offsets and a temporary tuple of byte values
per exposure. This setup can outweigh any benefit for short profiles or
single images. Each output still requires 2k bytes. The specialist builds
and releases all selection data within the call.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later. It
compares all four readers to a byte-by-byte reference and checks empty,
padded, descending, repeated and nonuniform selections.
