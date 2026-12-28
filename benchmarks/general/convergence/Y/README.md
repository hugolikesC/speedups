# Packaging line feed mode at shift handover

A shift report needs the final requested feed setting for each packaging
line. The input is a starting setting and a chronological event log. The
output is a tuple of final settings in input order. This is an offline
model of the requested setting. Actual throughput is outside the model.

## States and events

States 0 through 5 encode automatic mode at levels 0 through 5. States
6 through 11 encode manual mode at the same levels. A level change stops
at the nearest endpoint. A mode selection preserves the current level.

| Code | Event | Automatic mode | Manual mode |
|---|---|---|---|
| 0 | Steady supply | Hold | Hold |
| 1 | Growing backlog | Raise one level | Hold |
| 2 | Low supply | Lower one level | Hold |
| 3 | Select manual | Enter manual | Hold |
| 4 | Select automatic | Hold | Enter automatic |
| 5 | Manual increase | Hold | Raise one level |
| 6 | Manual decrease | Hold | Lower one level |

Starting at state 2, events 1, 3, 2, 5, 4, 2 give states 3, 9, 9, 10, 4,
3. The low supply signal during manual operation leaves the level alone.
No single event resets the state. Selecting automatic and then receiving
five backlog signals ends at state 5 from any start.

## Histories

Each seed produces twelve synthetic shifts of seven to nine hours at
five-second intervals. Automatic stretches last 40 to 120 minutes and
manual stretches last 5 to 25 minutes, with a selector event between them.
Steady supply has a 4 percent chance each of switching to backlog or low
supply per sample. Either condition returns to steady supply with probability
45 percent per sample. In manual mode a trim replaces the supply reading
on 1 percent of samples, with either direction equally likely. The final
stretch stops at handover.

## Specialist

The most recent selector determines the final mode. Without a selector the
initial mode persists. Backward byte searches delimit each mode interval
and locate its effective increases and decreases in reverse order.

The processed suffix maps an incoming level x to x plus a shift, clipped
between two bounds. Initially the shift is zero and the bounds are 0 and 5.
Prepending an increase adds one to the shift and raises the lower bound to
at least the new shift. Prepending a decrease subtracts one and lowers the
upper bound to at most 5 plus the new shift. These updates follow by applying
the clipped step to the two possible endpoint levels before the suffix.
Once the bounds meet, every earlier level yields that same final level.

Each search cursor moves only backward. The worst case is linear work and
constant auxiliary storage per history. Alternating corrections can retain
the effect of the starting level for the entire shift. The specialist
assumes the event meanings and two equal blocks of states given above.

Run `python3 -B check.py` with Python 3.10 or later. It compares the
specialist with forward table replay, including all event sequences up to
length three from every starting state.
