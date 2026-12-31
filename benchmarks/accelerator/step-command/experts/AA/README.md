# Counting full archive copies by week

The archive begins on Monday. It saves on Monday, Wednesday and Friday, then adds feeds after Sunday intake. Live records equal the newest copy plus pending arrivals.

Weekly intake grows by a fixed amount g. After w complete weeks, live records increase by w times the first intake plus g times the number of pairs of weeks. Each week writes the starting live count three times. Its daily arrivals appear in three, two, two, one, one, zero and zero copies respectively. Summing these contributions gives a cubic in w.

Subtracting weekend arrivals recovers Friday’s copy. Removing earlier arrivals recovers Wednesday and Monday. The final six or fewer days update these offsets directly.

Work uses a fixed number of arithmetic operations. Through 100,000 weeks, fewer than 1.6 × 10¹³ live records and at most 300,003 saves keep writes within signed 64 bits. Longer runs use big integers for growing totals. The bounds depend on the supplied rates and feed growth.
