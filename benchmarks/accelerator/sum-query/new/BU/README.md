# Checking lumber yard collection times

A yard wants to know how closely its paperwork and forklift timings explain the time customers spend collecting lumber. Each pickup records a ticket number, route, bundle count and elapsed seconds. Each route identifies an office, a forklift class and the number of lifts per bundle. Some bundles need a second lift at a staging area.

The desks and trials tables record an office or forklift class, sample number, duration in seconds and observed frequency. Pair each applicable paperwork time with each applicable lift time. The predicted visit takes one paperwork interval plus all the lifts. Sum the squared differences from recorded visits, weighting each pair by the product of its frequencies.

The result is a total in squared seconds. More observations give a route more influence. The synthetic model assumes independent timing samples and omits queues and equipment breakdowns.
