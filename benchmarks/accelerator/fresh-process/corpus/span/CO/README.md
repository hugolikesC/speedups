# Line sizes in documentation sections

An offline reader can use the shortest line, longest line and total byte count to plan text buffers. Lengths count UTF-8 bytes without line endings, capped at 2,147,483,647 per line. Display width depends on rendering.

Pages rank by the number of distinct other pages linking to them, with ties broken by relative path. Keep up to 512 pages, 4,096 lines per page and 65,535 lines overall. Request each retained page first, then take turns requesting section bodies in heading order until reaching 1,024 requests.

Bodies exclude their own heading and include nested sections. Empty bodies give empty ranges. The scanner recognizes hash headings outside simple backtick and tilde fences. It ignores underlined headings and may truncate the last section on each page.
