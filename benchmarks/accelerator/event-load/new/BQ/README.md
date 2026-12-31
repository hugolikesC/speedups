# Photobooth hire sessions

A rental company wants to know how many quarter-hour slots require each number of booths. The booking window begins on Monday at 8 am. Each ledger line adds a signed booth count from its opening slot up to, but excluding, its closing slot.

The synthetic diary favors Friday and Saturday evenings. Daytime functions and evening parties book one to four booths for two to six hours. Some bookings add a booth for arriving guests or keep one running after the main session. Early pack-up and cancellations subtract only from an existing hire. Bookings can overlap, and records remain in booking order.

The direct calculation records changes at both boundaries and counts running totals, including idle slots. Its storage grows with the planning window. Large horizons test generation only. The model omits travel, setup and fleet limits, so the result describes demand before capacity checks.
