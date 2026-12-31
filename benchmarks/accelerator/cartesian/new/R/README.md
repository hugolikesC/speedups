# Keeping projected effects aligned with moving scenery

A stage designer wants to know how far a projected effect could drift from a moving panel. Each motion segment specifies horizontal and vertical speeds in millimetres per second, prediction lead in milliseconds and duration in frames. Separate synthetic tracking and display records pair two signed offsets in micrometres with a delay in milliseconds and an observation count.

Combine each segment with every tracking and display record. A speed multiplied by a timing difference gives micrometres directly. Weight the squared distance by duration and both observation counts. To obtain mean squared error, divide the total by the product of the three tables’ final-column sums.

The model assumes independent samples, constant velocity and no panel rotation. Run `python3 -IBS -bb check.py`.
