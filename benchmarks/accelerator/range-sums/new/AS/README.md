# Comparing column balance across paragraph spans

A layout editor audits a two-column excerpt template. It considers every contiguous span of at least two paragraphs and every paragraph boundary where that span could split into two nonempty columns. The three indices identify the final paragraph, the last paragraph on the left and the first paragraph in the span.

The wider left column includes a heading. Paragraphs use a fixed number of lines in each column, with extra lines on the narrower right. The seed selects line height, paragraph spacing, line counts and heading height in the template.

Each layout contributes the squared difference between column heights, measured in square pixels. The total gives larger imbalances more weight. The direct loop visits every layout. It assumes uniform paragraph heights within each column and ignores word wrapping, page limits and breaks within paragraphs.
