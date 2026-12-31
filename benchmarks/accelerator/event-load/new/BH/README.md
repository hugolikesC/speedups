# Call demand during a product launch

A support planner counts minutes at each staffing balance. Each active call needs one agent. A transfer briefly needs a second. Scheduled teams subtract their available seats. Positive levels indicate unmet demand, negative levels show spare seats and zero includes quiet periods. Every interval excludes its ending minute.

The seeded schedule distributes records across up to four announcements with different audience sizes and technical call rates. Each audience group gets its own release delay. Some callers respond immediately, most arrive over the next 45 minutes and others follow up later. Technical calls last longer and can include a transfer. The record count includes staffing and transfer intervals.

Short timelines compress an eight-hour launch with outward rounding. Long timelines separate announcements. These synthetic scenarios omit queues, abandonment and staffing changes in response to demand.

Run `python3 -IBS -bb check.py` for small comparisons and large-time generation checks.
