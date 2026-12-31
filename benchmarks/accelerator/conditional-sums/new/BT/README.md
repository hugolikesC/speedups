# Railcar cleaning charges

A depot pulls a passenger train through a cleaning bay one car per cycle. Position x counts cars ahead of the current car, starting at zero. The invoice includes a basic wash in cents for every car. Waiting beyond the first few cycles incurs a charge per minute. The allowance resets for each train.

The two end cars need cab detailing. Their indices are the roots of a quadratic. A single car gets this charge once. Among the intermediate cars, one catering coach and sometimes an adjacent dining car require table cleaning. A second quadratic includes both ends of that section. Its roots coincide for one catering coach.

The model assumes parallel detailing crews keep the cycle length fixed. Rates and coach layouts are synthetic. Very large lengths test arithmetic limits. The independent check counts billable cars and totals excess waiting cycles using a triangular number.
