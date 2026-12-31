# Freight manifest review

A freight operator counts possible audit assignments by destination zone.
Each manifest names an origin warehouse. Neighboring warehouses share a
pool of review desks. Each package belongs to one manifest and has a
handling class with its own checklist. An assignment pairs a package
status record with one eligible desk and one applicable check.

The input size sets the number of status records. Packages average about
two to three records, with some still awaiting a scan. Reader retries
produce duplicate records that count separately. Confirmed records add
credit, reversals subtract it and pending records contribute zero credit.
Priority, warehouse exposure, package value and check severity can each
double that credit.

Every record traces back to exactly one warehouse. At most six desks and
five checks apply, so each record contributes at most thirty combinations.
The model assumes all shifts are eligible and ignores desk capacity,
event chronology and actual assignment decisions.
