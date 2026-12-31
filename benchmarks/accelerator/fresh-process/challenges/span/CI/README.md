# Wide windows with occasional rewinds

Most requests advance both endpoints through a sequence of signed readings. A running sum or a queue of candidate extrema can discard readings as the left endpoint advances. A single backward step can make those readings relevant again.

In the descending sequence of 33 readings, the window from 12 through 32 expands left to start at 4. The maximum rises by eight while the minimum stays fixed. Another case moves only the right endpoint back. Others revisit equal extrema, collapse to an empty interval or replay a whole pass.

The two largest batches each contain 240 windows spanning more than half the input. They rewind once or twice. Every other step retains at least nine tenths of the larger window.
