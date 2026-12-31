# Forecasting rail car pool balances

A dispatcher estimates the net cost of keeping a freight car in a shared pool. Each state is a dispatch instruction. Following it charges handling, mileage and daily hire in cents, then subtracts the contract allowance for a loaded movement. A negative balance means allowances exceeded charges. The result includes the next instruction.

Each pool rotates through round trips with matching outbound and return distances. Outbound cars carry loads. Some return empty. A spare final slot represents an overnight hold. Separate siding routes merge at yards before feeding these circuits. Shuffled identifiers separate numbering from route order.

Cars released together often start at the same instruction. Forecasts count dispatches, so longer journeys can incur several days of hire in one step. These synthetic agreements omit delays, capacity constraints and future rate changes. Extreme horizons test arithmetic only.

Run `python3 -IBS -bb check.py` for small exact comparisons and generation checks.
