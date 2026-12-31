# Auditing markup around documentation headings

A documentation editor can compare markup in headings and their section bodies. Select up to 128 nonempty documents by the number of distinct other files linking to them. Relative paths break ties.

In each document, take the first heading with the longest body ending at the next heading of any level or at file end. Recognize hash headings outside backtick and tilde fences. Underlined headings and nested blocks are outside this approximation. Treat a headingless document as one body. Keep the first 1,024 bytes of each selection, backing up to a UTF-8 boundary.

Heading and body queries count backticks, double asterisks and the literal link delimiter `](`. Bodies also count triple backticks and triple tildes. Matches may overlap within a range. Four consecutive backticks give two triple hits, even inside code.
