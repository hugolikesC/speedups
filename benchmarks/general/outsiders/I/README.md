# Shuttle reservations on a route with ten stops

This application uses the stock operation from trial I. A departure starts
with its coach capacity. Each stop releases the seats of people leaving
and takes seats for people boarding. A departure passes when the free seat
balance never goes negative. The service desk needs a single Boolean for
the entire timetable initially and after every replacement.

A coach with six seats and changes of −4, −2, +1 and +5 fills up at the
second stop and finishes empty. A five-seat substitute fails at the
second stop, even though the final balance is positive.

## Two editing patterns

Both cases start with the same twelve departures. Each booking covers an
interval of stops. Most groups travel across the town centre. Everyone
gets off by the final stop. Riders on separate legs can use the same seat.

* In the ordinary case four booking desks revise temporary group holds.
  They can place or withdraw a hold, adjust its size or move it between
  departures. Releasing the old hold and adding the new one are separate
  events. Several departures can be over capacity at once.
* In the adverse case a planner previews substitute coaches against fixed
  bookings. Closing each preview restores the original coach before the
  next preview. A failed preview leaves no intervening edits to defer.

The original inventory example changes the balance history as orders and
replenishments change. These trips end with their initial seat balance.
The preview case changes just the starting capacity, keeping the full
sequence of stops intact.

## Specialist and limits

The required seat count is the largest cumulative passenger load, including
zero at departure. The specialist computes this once per initial profile
and again when that departure's changes differ. It compares each new
capacity with the requirement and adjusts a count of failing departures.
A zero count means the timetable passes. All state belongs to one call.

Profile comparison can inspect every stop. A new profile also requires a
complete scan, even if an early stop already fails. The rule ignores seat
preferences and whether two departures use the same physical coach.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later. The
check compares every ordered result and its exact type with a fresh
calculation, including overlapping failures and restorations.
