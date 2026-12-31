# Reviewing Markdown table widths

Editors can count table rows up to 80 columns, from 81 through 100, from 101 through 120, and above 120. Each result also totals nonspace characters, including pipes and punctuation. Source width counts Unicode code points with four-column tab stops. Rendered widths can differ.

Files with more distinct incoming links from other documents come first, with relative path breaking ties. A matching pipe header and divider start a table. Headers and pipe-bearing body rows count. Dividers and fenced code are skipped. Nested Markdown can confuse this simple parser.

The extractor keeps the first 65,535 rows, which may cut a table short. Both row measures saturate at 2,147,483,646. It selects up to 256 distinct review windows, starting with the retained corpus, then files, tables and 40-row panels within long tables.
