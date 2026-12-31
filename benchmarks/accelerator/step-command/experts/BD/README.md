# Scaling a duplex print manifest

Each slot charges the four cartridge meters for the front and reverse
batches already in place. The reverse batch also joins the finished count.
Only then do the batches move. Proof copies leave after front printing.

After three slots, the load and proof entries in the manifest determine
all three batch sizes. Another complete period returns those batches to
the same state. Since the totals never affect a batch, each period adds
the same five increments.

The specialist saves the state after three slots plus the requested
remainder. It measures the increments between slot three and the end of
one further period, then adds them once per complete period. Short jobs
stop at the requested slot.

Each manifest spans four to nine slots, so the replay takes at most twelve
slots. With at most 1,517 sheets per batch, the generated meters stay below
750,000 microlitres during replay. A division check selects arbitrary
precision before scaling could overflow. This calculation assumes
uninterrupted production with the specified proof removal and drying delay.
