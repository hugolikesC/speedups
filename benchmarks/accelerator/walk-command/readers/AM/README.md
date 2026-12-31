# Reading a workflow from compact JSON

The reader counts commas before the first closing bracket to size the successor and cost arrays. Counting opening brackets in the query section gives the pair count. Each allocation respects the element limit and a minimum remaining byte count. Malformed punctuation can inflate these estimates, so the reader still checks every token and discards partial results on failure.

A cursor consumes adjacent punctuation together. Spaces, tabs and line breaks take a separate path. An optional minus must touch a digit. A first zero ends the number, allowing negative zero. Limiting each magnitude to six, seven or sixteen digits prevents overflow before range checks.

For long tick counts the reader validates eight ASCII digits together and combines adjacent pairs into larger groups. A miss resumes ordinary digit scanning. The extra counting passes cost time but allow exact output sizes with constant auxiliary space. The input remains unchanged.
