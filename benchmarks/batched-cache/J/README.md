# Billing forecasts and parcel manifests

Run the checks in this directory with Python 3.10 or later. Only the standard library is needed.

```sh
python3 -B check.py
```

`cases.py` exports `cases(seed)`. Each of its two triples contains a name, a function that takes one string request ID, and a list of request lists. The records and business rules are invented. Each application uses its own deterministic random stream derived from the supplied seed.

## j-billing

Six branches produce a three-month forecast every month for a year, starting in October 2023. Each of the 72 batches is one branch report. Accounts keep their usual billing day. More accounts use familiar dates such as the first or fifteenth, and each new report overlaps the previous one by two months.

An ID such as `2024-02/31` asks where a recurring day of 31 falls in February. Clamp the day to month end. If it lands on a weekend, use the next Monday unless that would leave the month, in which case use the preceding Friday. The result is an integer in `YYYYMMDD` form. For example, `2024-02/31` gives `20240229` and `2024-03/31` gives `20240329`. The calendar treats Monday through Friday as working days. It ignores holidays and time zones.

## j-parcels

Each of 50 loads has a common carton size, a mixture of other cartons and occasional long packages. Small measurement differences and varying contents give most parcels unique IDs. About one parcel in twelve comes from a small catalogue of kits with fixed measurements.

The ID gives `grams/length/width/height` with dimensions in millimetres. Divide the volume by 5,000 to get its equivalent weight in grams. Take the larger of the two weights, then round up to a multiple of 500 grams. The implementation scales before dividing to keep the calculation exact. For example, `990/230/160/90` gives `1000`. A side over one metre or a rounded weight over 31,500 grams requires separate handling and returns `None`. Different measurements can land in the same weight band even when the request IDs never repeat.

## Verification

The checks compare both seeds, `131047` and `700823`, against independent calculations. They enumerate weekdays throughout a 400-year Gregorian cycle and check parcel rounding against exact fractions around each weight boundary. They also verify the report overlap, list and result types, repeatable generation and answers under reversed evaluation order.
