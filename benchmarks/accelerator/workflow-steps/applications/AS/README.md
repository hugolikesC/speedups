# Skipping lines on a scrolling news display

A display repeats a bulletin continuously. Each state identifies the first word of a line. Synthetic news items vary in length and letter width. Their opening words serve as bookmarks. Preview requests revisit a recent start, choose a bookmark or jump to an arbitrary word.

The compositor fits as many complete words as possible with at least three pixels between them. Spaces normally occupy six pixels. A line with 90 pixels of ink and two spaces needs 102 pixels. In a 100-pixel column it contributes −2. Each request returns the next unread word and the net spacing adjustment across the requested lines.

Different starts can reach the same break. Sliding the start forward preserves a fitting suffix, so the generator only extends the far end. A line can cross the end of the bulletin. The model ignores hyphenation and allows unlimited stretching. Opposite adjustments can cancel.
