# Reusable bottle credits on recurring orders

A refill service forecasts credits over a series of pickups. Each state identifies an order schedule, the next pickup and the stamp balance on a reward card. The service refunds returned bottles, charges deposits for replacements and adds one stamp per return. Completing a card pays a bonus. Some plans carry surplus stamps forward. Others discard them, allowing different balances to converge.

Orders vary around a regular quantity with occasional six-packs. Customers usually return the previous order in full. Sometimes one bottle is missing. Each cycle starts by collecting bottles issued at the previous cycle's last pickup. A short deposit-only plan fills any leftover states. Previews sample arbitrary states with extra weight on empty cards at cycle starts.

Each answer gives the next state and net credit in cents. The model repeats the same shortages and prices every cycle.
