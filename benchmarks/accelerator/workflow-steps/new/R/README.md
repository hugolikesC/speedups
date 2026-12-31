# Guest contact across ride station rotations

A slot identifies a station and a phase of a ride crew's repeating schedule. Each phase lasts twenty minutes. Greeting visitors generally takes more guest contact than backstage support. The signed cost of each slot is its planned guest contact in minutes minus a ten-minute target.

Every operator on a team advances the same number of stations at handover, usually one. This assigns exactly one operator to each station. Different crews have independent schedules. Requests start at opening or during a shift. Each answer gives the next slot and cumulative minutes above or below target across the completed blocks.

The synthetic schedules repeat fixed estimates. They omit queues, absences and schedule changes. Large inputs represent many rosters, and long horizons test integer accounting. Run `python3 -IBS -bb check.py` for a hand example, small comparisons and large-horizon generation checks.
