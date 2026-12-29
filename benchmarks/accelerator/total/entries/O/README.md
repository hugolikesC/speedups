# Share finishing work across changing blocks

Tiny jobs run directly. Each block of up to 1024 items samples up to
32 keys at each end. A repeat within this sample or against the previous
sample counts toward a one-in-sixteen threshold for using
`functools.cache`.

Recurring inputs can reuse the whole computation. Distinct inputs can
still share the same finishing cache. Prepared samples supply their
actual output positions. Copying one answer across a block requires
checking every key. Caches last one call and can grow linearly.

This requires pure, total callbacks and one exact key type per stage,
either int, str or bytes. Preparation can run out of order. Rechecking
each block can catch late repetition and bypass caching after reuse drops.

Distinct ends can hide 960 identical middle items. Repeating ends can
send a largely unique block through two unnecessary caches.
