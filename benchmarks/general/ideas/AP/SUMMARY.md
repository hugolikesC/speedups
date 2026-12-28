# Short-circuit evaluation with a budget for prediction errors

A validator accepts a record only if all 64 fields are in range. A direct scan starts at field 1 and stops at the first failure. Suppose the failing field cycles through 56, 63 and 48. Retesting the last failure misses the cycle. After field 56 fails, the validator can learn to try field 63 early on the next record.

The output is one Boolean per record in input order. Checks must always terminate, be deterministic, have no side effects and be safe to run in any order. Their outcomes can be correlated. Reordering is unsafe if the caller needs the first error or if an array access depends on a prior bounds check. The same technique works for a disjunction by stopping on the first true result.

## Learning the sequence

The validator in `experiment.py` checks the first three fields in order. If any fails, it rejects the record without consulting the predictor. For records that clear this guard, the predictor remembers the observed failure position, with one extra state for a clean record or a cold start.

Each state has one table entry for its last observed successor. Seeing the same successor twice in a row from that state confirms the prediction. A disagreement replaces it with a tentative entry. Ordinary scans train the table during warm-up and whenever probing is disabled.

With a confirmed prediction and sufficient credit, the validator probes one later field immediately after the guard. If that field fails, four checks suffice to reject the record. If it passes, the validator resumes the original order and skips the field it just tested. No field is tested twice. Acceptance still requires every check to pass.

## Bounding mistakes

A probe costs one extra call exactly when it passes and an earlier field fails. Otherwise, the validator makes at most as many calls as a direct scan. Even a hit can save zero calls. If fields 4 and 64 both fail, probing field 64 after the guard still takes four calls, exactly what direct order needs.

The credit balance starts at zero and is capped at 64. A probe requires a full balance. Each extra call spends all 64 credits. After an ordinary scan or a passing probe, the validator knows how many calls direct order would have made and adds that many credits up to the cap. A guard failure or a rejecting probe leaves credit unchanged.

From a cold start, every stream prefix has at most one extra call per 64 direct calls, even before counting any savings. Each loss consumes 64 credits earned from observed work. The bound holds even if the workload changes abruptly.

## Observed costs

The demonstration kept state across 128 records with one recurring failure, 1,024 unrelated records and 192 records with the three-field cycle. All three policies returned identical Booleans. Across all 1,344 records, direct order made 55,646 calls. Trying the previous failure first took 48,006 calls. The predictor used 38,967.

On the cycle, the predictor used 1,130 calls against 10,688 in direct order. On the first 128 records, trying the previous failure first took 188 calls against the predictor’s 683. On unrelated records, the predictor made 37,154 calls against 37,150 in direct order. It updated the table 979 times despite probing only eight times.

The 16,679 calls avoided relative to direct order must pay for 65 initial table slots, 1,300 table reads, 989 table writes, 11 credit updates and 994 extra calls to the scan routine. Cheap checks or one unusually expensive probe can erase the benefit.

## Other applications

The variant in `trial.py` follows a predicted sequence through one unexpected result. A second surprise disables probing until a scan confirms a prediction. Three programs look for unresolved notes in rotating catalog exports, clip points along a rotary inspection path against a convex boundary and check workshop reservations against maintenance windows. An adverse case feeds unrelated reservations through the same calendar checks.
