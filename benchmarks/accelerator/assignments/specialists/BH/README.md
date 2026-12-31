# Counting how long each increase stays in the panel

Let a and b be the next two increases in the saved state. The first row widens the panel by a before counting stitches. That increase contributes on its own row and on every later row. Over t rows, let q be the number of complete pairs and u equal t minus q.

The u occurrences of a contribute for t, t−2, t−4 and so on rows. Those durations sum to u(q+1). The q occurrences of b start one row later and their durations sum to qu. Together they add u times the quantity q(a+b)+a to the formed count, alongside t copies of the original panel width and both borders.

Each complete pair adds a+b to the panel. An odd final row adds a and swaps the saved increases. The supplied order determines the first increase regardless of the recorded row count.

This formula handles signed inputs. It assumes fixed borders and alternating increases. It uses a constant number of integer operations, with quadratic growth at most.
