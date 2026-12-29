# Stop at the last line containing a hash

A backward search finds the last hash. Without one, the index is empty. Otherwise the line containing it is the last possible heading. If the document starts with a hash and a space, the parser handles that first line directly, avoiding a copy of the whole document.

The regular expression searches for newlines and starts each marker alternative with a literal character. It consumes spaces and tabs before capturing a title. Most titles can then go straight into the result. A fence closes only when the same character repeats at least as many times as in the opener, followed solely by spaces or tabs. A trailing carriage return keeps it open.

Work and temporary storage are linear in the worst case. The search collects possible headings even inside fences, so a block full of comments can allocate many titles that the parser discards.
