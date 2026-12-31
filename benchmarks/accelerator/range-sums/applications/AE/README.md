# Storage for timelapse transition previews

An editor considers cuts between adjacent segments of a timelapse. The input size counts evenly spaced edit boundaries. Three distinct boundaries specify the start, cut and end. Each segment includes its first frame and excludes its end boundary, so the frame at the cut belongs to the second segment.

For every candidate pair, a preview tool saves a header, a timestamp for each frame and a rectangular grid of similarity scores. Each frame before the cut gets one score against each frame after it. The seed selects frames per interval and byte widths. Four boundaries yield four candidate pairs.

The sum gives the bytes needed to retain all records separately. It excludes image data, compression, alignment padding and sharing between records. It estimates storage without calculating the similarity scores.
