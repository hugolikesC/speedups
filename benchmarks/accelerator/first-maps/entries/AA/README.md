# Centered crops for museum gallery thumbnails

A museum prepares object photographs for tiles in several gallery layouts. Each metadata row contains a filename without spaces, the stored image dimensions, a clockwise rotation in degrees and the requested tile dimensions. The fields are printable ASCII bytes separated by single spaces. Dimensions are positive pixel counts in width by height order. The four allowed rotations are 0, 90, 180 and 270 degrees.

For example, `vase.tif 4032x3024 90 960x540` becomes `vase.tif rotate=90 crop=0,1165,3024,1701 resize=960x540`. Crop coordinates give the left edge, top edge, width and height after rotation. The output describes the operations in order. No image files are needed.

## Choosing the rectangle

After a quarter turn the width and height exchange places. Dividing the tile dimensions by their greatest common divisor gives the smallest integer rectangle of the requested aspect ratio. Every exact match is an integer multiple of that rectangle. The smaller of the two whole scale limits gives the largest crop that fits. Centering leaves any odd spare pixel on the right or bottom. All generated photos are large enough to fill the requested tile without enlargement.

## Reusing the plan

The synthetic collection groups photos by camera and requested layout. Serial numbers occupy separate blocks of 10000 for each seed, so even 8192 rows have distinct filenames. Different photos often share dimensions, rotation and tile size.

The batch function groups exact input rows in first occurrence order. For each distinct row, all bytes after the first space determine every part of the output except the filename. The first row with each such suffix pays for the complete conversion. Later rows with the same suffix attach their own filename to the saved instructions. Exact duplicates reuse the complete plan at every requested position. Both dictionaries are local to the call.

For bounded row lengths, expected dictionary work is linear in the batch length. The number of geometry calculations equals the number of distinct metadata suffixes. Memory includes one plan per distinct row, one saved instruction string per distinct suffix and the output tuple. If nearly every photo has different geometry, splitting rows and maintaining two dictionaries can cost more than direct conversion.
