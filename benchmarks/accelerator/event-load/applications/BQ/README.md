# Server capacity for product previews

A storefront shares rendering workers across product launches. Each server lease adds available slots. Preview jobs subtract their requested slots. The histogram reports how many ticks the pool spends at each balance. A negative balance gives the extra slots needed to avoid delays. Zero includes both idle periods without leases and fully booked periods.

A small pool starts before publication. Larger releases add capacity after the initial rush. One fifth of requests arrive at launch on average, half arrive over the next three seconds and the rest follow more gradually. Thumbnails, color changes and rotating views occupy one, two and four slots respectively. More complex jobs run longer. Successive launches may overlap or leave gaps.

Millisecond boundaries round down onto the requested timeline. Short jobs can disappear at coarse resolutions. The model omits queues and retries. The direct histogram uses one change array and scans every tick on small timelines.
