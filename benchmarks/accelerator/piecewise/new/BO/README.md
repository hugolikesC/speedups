# Splitting a print queue across two presses

A print service schedules jobs from shortest to longest. Let A be the copy count for the first job. Each subsequent job needs two more copies. The shop reserves enough local press time for 40 to 75 percent of all copies, rounded up. A partner prints the remainder at a higher rate per copy. Each press charges a setup fee for each job it handles. All prices are in cents.

The first x jobs require x(A + x − 1) copies. Comparing this total before and after each job with the local capacity identifies which press to bill. An exact fit incurs one setup fee. If a job crosses the limit, both presses charge setup and only the overflow copies pay the partner rate.

The model assumes equal press time per copy, unrestricted partner capacity and no reprints. An empty queue costs zero. Very large queues test integer precision.
