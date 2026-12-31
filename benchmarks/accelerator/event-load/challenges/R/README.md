# Short changes within long periods of steady load

Each interval includes its start and excludes its end. A one-tick cancellation in pinhole leaves eight ticks at five. In handoff the middle tick changes from a baseline of minus six to four. Simultaneous starts and stops consume no time.

Seams checks the first and last ticks. Channel leaves two genuinely uncovered ticks. Shadow combines uncovered time with exact cancellation. In nest, two identical contributions cancel the surrounding deficit for five ticks, except for a single deeper dip.

Drift visits each offset sixteen times for one tick and sixteen times for two ticks. Tower stacks 2,148 identical intervals and crosses the signed 32-bit limit. Both require exact integer arithmetic. The checker recomputes every span from its covering intervals and verifies three short timelines tick by tick.
