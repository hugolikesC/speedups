# Quoting a community gym for a tournament

A club books one or two courts for n consecutive half-hours. Slot x counts from zero. During qualifying heats, parallel matches require extra courts, up to four in total. The gym charges a higher court rate during peak hours. Prices are in cents.

Each court receives a discount based on elapsed booking time, including courts added later. The discount grows by a fixed amount per slot until it reaches a ceiling. Outside the regular staff shift the club pays for one attendant. Key collection and return cost one fee per affected slot, so a single-slot booking incurs only one fee.

The roots of each schedule polynomial mark the first and last included slots. Synthetic windows scale with booking length. Very large sizes test arithmetic limits. They do not represent realistic bookings.

Run `python3 -IBS -bb check.py` to compare short bookings with an itemised invoice.
