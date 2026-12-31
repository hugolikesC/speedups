# Auditing relative links before moving a page

Each document contributes a separate window of destination text from simple inline links and reference definitions. The index keeps relative fields, including fragments and titles, separated by newlines. Known outgoing links supply source-relative paths in literal UTF-8 and percent-encoded form.

Each answer counts overlapping occurrences of one spelling inside that source window. A path can also occur in a longer name or a title. Nested parentheses, alternative spellings and other Markdown syntax can hide matches. A zero count cannot establish that a link is absent.

The builder follows input order. It skips fields that do not fit, keeping up to 512 bytes and eight distinct search terms per document. Terms are at most 64 bytes. The index stops at 131,072 bytes or 1,024 requests.
