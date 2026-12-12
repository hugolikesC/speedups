# Interactive form validation

`workload.cases(seed)` builds two synthetic editing sessions. Each returns an initial input tuple, a fixed graph of pure callbacks, an ordered tuple of requested indices and a list of edits. Apply the dictionaries in order, starting with the empty first edit. Each answer includes every requested value.

| Case | Inputs | Nodes | Targets | Frames | Node calls in a full replay |
| --- | ---: | ---: | ---: | ---: | ---: |
| `service-desk-hours` | 288 | 465 | 129 | 105 | 48,825 |
| `shelf-label-preflight` | 195 | 686 | 110 | 60 | 41,160 |

## Service desk hours

A schedule editor covers eight desks over a seven-day week. Each day has an open switch, opening and closing times and an optional break with a start and end. An open desk needs a same-day interval with increasing times in `HH:MM` format. A break must lie strictly inside that interval. Closed days retain the text but contribute zero minutes.

After the initial display, each edit replaces one field. The operator moves a weekday shift, removes and re-enters lunch, then previews weekend service. A partially typed time can change a field while the issue shown to the user stays the same. A valid day can still leave the desk short of its 40-hour weekly target.

The outputs give each day’s issue and net minutes in desk order, then each desk’s weekly minutes and shortfall, then a single integer indicating whether the form can be saved. An invalid day sets its minutes and both weekly figures for that desk to `None`. All eight desks must have valid schedules and meet the weekly minimum before saving.

## Shelf label preflight

An operator checks 12 shop price sheets, each with 48 products across six departments. Each shop supplies a currency prefix, decimal separator and standard printer profile. A sheet includes names with pack sizes, regular prices, optional sale prices and promotional captions. Prices use integer hundredths.

Each shop has five previews. The operator imports a sheet, repairs discounts and missing captions, switches every label from a 26-byte to a 15-byte line limit, pastes short names and captions, then removes the offers. The size change edits one setting shared by all labels. A replacement sheet writes all 195 inputs at once.

The printer accepts two UTF-8 lines after whitespace folding. The byte limit applies to each line separately. A sale price must be positive and below the regular price. Only offers require captions. Checks report the first issue in priority order, starting with the title, then the price, missing caption and second-line overflow. Each product returns its issue and printable bytes, with `None` for the absent result. Valid packets have one LF between lines. Department and overall totals count blocked products and bytes ready to print.

## Verification and scope

Use Python 3.10 or newer with the standard library.

```sh
python3 -B -bb check.py
```

The checker validates graph bounds, reachability and value types on seeds 1 and 2. It calls each node again on reconstructed arguments and compares every target against independent calculations from the input fields. Each seed also has a fixed SHA-256 digest covering the initial values, graph structure, ordered edits and complete answers.

Setup creates the graph and edit history. The cases model validation and preview updates. They omit overnight shifts, time zones, printer protocols and actual store policy. The call counts describe full recomputation, with no performance claim.
