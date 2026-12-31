# Markdown line lengths and byte totals by directory

A documentation editor can see whether a few long lines account for most of a directory’s bytes. Each report covers direct files in path order. Its eight requests count lines and sum UTF-8 bytes for lengths of zero, 1–40, 41–80, 81–100, 101–120, 121–160, 161–240 and over 240 Unicode code points. CR, LF and CRLF contribute bytes only. Markup counts as text.

Reports cover up to 128 nonempty directories ranked by distinct source files linking into them, then directory path. The root uses the empty path. Directories take turns contributing lines until 64,000 rows are collected. Truncated reports describe prefixes. Lines of 2,147,483,647 bytes or more are skipped. An empty corpus yields one report with zero counts.
