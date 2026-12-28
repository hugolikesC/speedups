# Which tipoffs need more time?

A local three-on-three basketball league runs two waves of games at neighbouring halls. In each four-team group, the opening winners play one another next and the other two teams also play. The desk wants the three largest projected delays in the next wave. Every report lists pairs of fixture ID and extra minutes, largest delay first, with smaller fixture IDs first on ties. It omits zero delays. An empty report means the whole wave still fits.

## Dispatch rule

Each court hosts one opener and one upcoming game. A live score tie reserves four minutes of overtime on top of the twelve-minute opening game. The desk removes that allowance when the tie breaks. This is a planning estimate.

The next fixture needs its assigned court five minutes after the opener there ends. Each team also needs four minutes after its own opener, plus four more if it changes halls. Take the latest of these three ready times, allow three minutes for warmup and round any positive delay up to a multiple of five minutes. For example, if the teams and court are ready at minute 24 for a game posted at minute 20, warmup pushes the earliest tip to 27. The desk recommends a ten-minute delay. Recommendations leave the published schedule unchanged until a revision arrives.

## Live data

Setup contains a hall ID per court, opening games as (start minute, home points, away points), and upcoming fixtures as (first feeder court, second feeder court, assigned court, posted minute). Courts and fixtures use zero-based row numbers. The feeder courts identify the two opening games that supply the teams. There must be at least three upcoming fixtures. Each frame supplies score replacements (court, home points, away points) and schedule replacements (fixture, court, posted minute). Apply both before reporting. All times and scores are integer values. Both waves keep one game per court and all posted tips lie on the five-minute grid.

The examples follow 24 fixtures across 24 reports. Local updates typically change one score. Turnover batches scores from twelve courts and moves games or revises times more often.

## How the stages fit

The ordinary implementation maintains projected finishes as scores arrive, then scans and sorts the upcoming fixtures. The integrated version asks a nested query for each fixture. It reads the current court assignment, asks when that court and both feeder courts finish, and returns the minutes available before tipoff. A venue swap therefore changes which opening game the fixture depends on. Several fixtures can share an opening finish, and unrelated edits can leave most queries reusable.

Those minutes feed the map that computes missing warmup time. The next stage rounds the shortage to a scheduling increment. Equal gaps and equal shortages recur across games. Ranking uses the rounded delays, so different shortages can tie. Positions are fixture IDs because the requests stay in fixture order. Only the selected positions need their delay amounts recovered for the report.

The query table and tracking of reads have setup and maintenance costs. Every report still requests all fixtures. The arithmetic is small and broad edits invalidate shared work. The checks compare complete reports in all four configurations against ordinary Python and include a hand-calculated sequence with a venue swap, ties at the cutoff and an empty report.
