# Measuring pixel travel in a sprite atlas

An animation editor compares pivot placements for a triangular sprite turning clockwise through 90 degrees. The score sums the squared distance between each opaque pixel center and its destination, in square pixels. A smaller score means less overall movement for the same cutout.

Coordinates increase rightward and downward from the region’s top left. Row y includes columns zero through y, including the diagonal. The seed chooses a pivot at a pixel corner. A pixel center lies half a pixel along both axes from its cell origin. After a quarter turn it lands on another center, so both displacement components are integer pixel counts.

The loop visits only the triangle. All covered pixels carry equal weight. The model ignores transparency within the shape, clipping at atlas boundaries and resampling. A pivot may lie outside the region.
