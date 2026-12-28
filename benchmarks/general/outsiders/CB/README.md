# Forecasting a thumbnail processing queue

This application uses the `tank` operation from trial CB to plan a pool of
workers processing batches of uploaded images. It models one queue and the
size of its worker pool. Individual assignments and image contents do not
enter the forecast.

At the start of each minute, add one worker if at least 20 batches are
waiting, or remove one if at most eight are waiting. Capacity stays between
zero and seven workers. Record each changed capacity as one byte. Next add
the incoming batches and let each worker process up to one batch. The queue
cannot go below zero. Charge the square of the selected worker count for
that minute, including unused capacity. This is a planning score that gives
extra weight to concurrent resource use.

The input holds the operation, the initial pair of queue size and worker
count, and a tuple of runs. Each run gives a constant arrival rate and a
duration in minutes. All are nonnegative integers. The answer contains the
final pair, cumulative score and complete ordered bytes of capacity changes.

## Two daily forecasts

* **Ordinary** starts with a quiet shift. Ten office hours each include a
  four to twelve minute upload burst amid routine imports. Arrivals taper
  off and then stop. This mixes short changes with long quiet periods.
* **Adverse** starts after an outage with 3,600 to 5,100 batches waiting
  and no active workers. The forecast revises the arrival rate every three
  hours. At full capacity the queue can shrink for hundreds of minutes
  without repeating a state, even with constant arrivals.

Both forecasts cover 1,440 minutes and combine adjacent equal rates. The
first uses intermittent demand and idle periods. The second separates
repetition of the input from repetition of the state.

## Specialist

`special` processes each change of capacity explicitly. During a stretch
with no change, queue depth moves by the arrival rate minus capacity each
minute. For a rising queue below maximum staffing, divide the distance to
20 by the positive drift and round up. For a falling queue with workers
present, use the distance to eight and the magnitude of the drift. Advance
at most that many minutes before checking again. If no change is possible,
consume the remaining run. The nonnegative floor can be applied once over
a constant drift. The score increases by duration times capacity squared.

The specialist uses constant working state besides the output. Within each
run, every quiet stretch either reaches the next capacity change or ends
the run. Frequent changes leave little to skip. The model assumes immediate
staffing changes and uniform work per batch. Small backlogs can remain
unserved with zero workers until the upper threshold is reached.

Run `python3 -B check.py path/to/trial.py` with the CB module. The check
compares all four implementations with a separate minute simulation and
repeats each forecast with its runs split into shorter pieces.
