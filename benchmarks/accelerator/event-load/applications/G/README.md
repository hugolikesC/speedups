# Studio lighting power and energy

A production manager wants to know how many minutes the soundstages spend at each combined power level. Each cue adds watts from its starting minute up to, but excluding, its ending minute. Multiply each level by its duration and sum to obtain watt-minutes. Divide by 60 for watt-hours.

Seeded setups normally contain 16 to 36 cues, absorbing short remainders. Successive setups share a stage until another would leave less than half an hour per slot. Additional stages then run in parallel. Work lights cover setup and wrap. Key and fill banks overlap during filming. Each take can add a booster or temporarily reduce the key bank. Practical lamps can share boundaries or switch partway through a take.

The model excludes standby power, fades and electrical losses. Extreme horizons test integer scaling only. Use the dense reference for short schedules. Run `python3 -IBS -bb check.py` for verification.
