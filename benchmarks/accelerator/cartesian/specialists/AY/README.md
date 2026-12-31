# Summing machining energy across possible days

The specialist assumes BP’s fixed expression and does not inspect the expression argument. Tables zero through two contain tray mixes (a, b, c, f), machine settings (x, y, z, m) and schedules (s, d, t, u). Each combination contributes the following energy in joules.

    60 × 86400 + 440sd + 300000u + st × (m × (ax + by + cz) + 16000f)

The sleeping load applies throughout the day. Powered seconds add the difference between 500 and 60 watts. Sum these loads and startup energy over schedules, then multiply by the numbers of mixes and settings.

For cutting, pair the sums of a, b and c with the sums of xm, ym and zm respectively. Keep each product within its setting row. Setup depends only on f and repeats for every setting. Multiply their combined energy by the sum of st across schedules.

A zero tray sum eliminates production work. Extra unused tables contribute their lengths. The calculation needs at most one pass per table and constant auxiliary space.
