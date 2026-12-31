# Previewing image placements on digital billboards

Each state displays one approved image for ten seconds. A request returns the next placement after the preview and the energy used above or below budget in joules. The starting image incurs the first charge. A zero-length preview costs nothing.

Each screen bank repeats a regular rotation, usually six to twelve images. Temporary promotions can resume at a booked slot or lead into a shared promotion. Related images have similar brightness. Record numbers follow ingestion order. Screens can start together, and varying the horizon leaves all starting placements unchanged.

The model divides a widescreen panel into 100 equivalent lighting units. Fitting a narrower image leaves black margins. Brightness times coverage gives the active units after rounding. Subtract the bank’s target and multiply by watts per unit and ten seconds. This estimate omits automatic dimming, idle consumption and transitions. Long horizons test arithmetic beyond realistic preview durations.
