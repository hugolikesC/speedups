# Skipping lines without markers

A page without a hash sign has no headings. For other pages, the scanner checks for backticks and tildes before looking for runs of three. It keeps the next position of each possible marker and visits the earliest one.

Only the first hit on a line can matter. A later hit would have a nonspace character before it, even if the first one was invalid. The scanner checks up to four preceding characters to distinguish legal indentation from a fourth space. It remembers the opening fence until a matching run of sufficient length ends with only spaces or tabs.

Each search moves forward, so total work grows linearly. The scanner avoids copying the entire page just to handle the first line. Pages full of link fragments or inline code can still require extra searches and many rejected candidates.
