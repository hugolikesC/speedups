"""Monthly receiving and storage ledger for an expanding carton archive."""


NAMES = ("benches", "staged", "stored", "carton_months", "charges_cents")
SOURCE = """benches += 1
staged, stored = 24 * benches, stored + staged
carton_months += stored
charges_cents += 75 * staged + 8 * stored"""


def generate(seed):
    # Opening stock has accrued storage charges. The latest intake may
    # be a partial load, already charged for receiving but still staged.
    profile = 104729 * seed + 7907
    benches = 1 + profile % 12
    stored = (profile // 12) % 2501
    staged = (profile // 30012) % (24 * benches + 1)
    elapsed = (profile // 100003) % 12
    carton_months = stored * elapsed
    charges_cents = 75 * staged + 8 * carton_months
    return benches, staged, stored, carton_months, charges_cents


def direct(state, ticks):
    benches, staged, stored, carton_months, charges_cents = state
    for _ in range(ticks):
        benches += 1
        staged, stored = 24 * benches, stored + staged
        carton_months += stored
        charges_cents += 75 * staged + 8 * stored
    return benches, staged, stored, carton_months, charges_cents
