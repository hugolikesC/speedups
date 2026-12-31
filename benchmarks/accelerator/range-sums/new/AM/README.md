# Normalizing a brush made of nested triangular stencils

A drawing program stacks triangular brush stencils at the same top corner. Their heights run from one through n pixels. Each stencil starts with a one-pixel strip and adds one pixel per successive strip. An overlapping pixel receives weight from every stencil covering it.

Count the grid steps from a pixel to the first position outside its strip on the left and right, and below its stencil. Multiply the three distances to emphasize the interior. The seed sets an integer gain on that product and a constant weight added to each visit. The total supplies the denominator for normalizing the brush.

With a constant of one and gain two, three layers contribute 3, 15 and 48 units, totaling 66. An empty stack yields zero and cannot be normalized. The calculation excludes clipping and color blending.
