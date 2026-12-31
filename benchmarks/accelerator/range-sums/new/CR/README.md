# Comparing active time across interval timer stages

An interval timer editor needs a measure of how unevenly a programme distributes active time. Each stage adds one repetition and extends every work interval by a fixed number of seconds. The seed selects the initial repetition count, starting interval length and increase per stage. Rest periods are excluded.

For each stage, multiply its repetitions by its interval length to get active seconds. Compare that total with every earlier stage, square each difference and add the squares. The triangular loop counts each pair once. Programmes with fewer than two stages return zero.

The result is in squared seconds. Larger gaps contribute disproportionately. To compare programmes of different lengths, the editor can divide by the number of pairs when that number is positive. The score describes programmed time alone and ignores changes made during playback.
