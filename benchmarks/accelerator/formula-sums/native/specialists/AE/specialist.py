"""Calculate the laundry bill in cents for equal bundles.

Check-in takes a fixed positive number of minutes per bundle. Dividing
the cutoff by this interval counts all completed bundles, including one
finished exactly at departure. The cutoff lies within the shift, so the
remaining count is nonnegative. All sheets pay the regular rate and only
sheets in those remaining bundles incur the express surcharge.
"""


def total(params) -> int:
    bundles = params["n"]
    regular = params["cutoff"] // params["minutes"]
    express = bundles - regular
    return params["sheets"] * (bundles * params["rate"] + express * params["rush"])
