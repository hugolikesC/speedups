# Banking a streak bonus

A replay starts partway through a streak. The three counters hold posted points, consecutive hits and pending bonus points. Each tick plays one recorded beat. A phrase lasts six to nine beats and repeats in order.

A hit posts 25, 50, 75 or 100 points and increases the streak by one. Its new streak length also earns that many pending points. A checkpoint immediately transfers the entire bonus, including this hit, to the posted score. A miss erases the streak and pending points. Posted points never earn a multiplier.

The streak grows at most linearly. Each hit earns its bonus once, so posted and pending points together grow at most quadratically. The same bound from zero and unit starting states bounds the offsets and coefficients of composed updates. The replay fixes the hit sequence in advance. It models neither player reactions nor changing difficulty.
