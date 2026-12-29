# Finding headings without splitting the page

The scanner uses `str.find` to locate the next hash, triple backtick and triple tilde. It remembers all three positions, so finding a heading never forces another search for a distant fence. A page without a hash needs just one search.

Only the first candidate on a line can follow the permitted indentation. The scanner finds the next newline, then checks the heading level and trims the title. A triple inside a title stays in the title.

For an opening fence, the scanner measures the full run of marks. It jumps to runs at least that long and checks indentation and trailing spaces or tabs before accepting a close. An unclosed fence hides the rest of the page.

Each search moves forward. Pages full of inline hashes still require many individual line checks. The rules match the reference subset, including its treatment of carriage returns.
