"""Two synthetic streams of exact requests for reporting applications."""
from calendar import monthrange
from random import Random


def billing_date(request):
    """Resolve YYYY-MM/DD, where DD is a recurring day, to an integer YYYYMMDD."""
    if len(request) != 10 or request[4] != "-" or request[7] != "/":
        return None
    try:
        year = int(request[:4])
        month = int(request[5:7])
        anchor = int(request[8:])
    except ValueError:
        return None
    if not (1 <= year <= 9999 and 1 <= month <= 12 and 1 <= anchor <= 31):
        return None
    start, last = monthrange(year, month)
    day = min(anchor, last)
    weekday = (start + day - 1) % 7
    if weekday >= 5:
        monday = day + 7 - weekday
        day = monday if monday <= last else monday - 3
    return year * 10000 + month * 100 + day


def billable_grams(request):
    """Round the greater of scale weight and volume weight up to half a kg."""
    try:
        grams, length, width, height = map(int, request.split("/"))
    except ValueError:
        return None
    if min(grams, length, width, height) <= 0 or max(length, width, height) > 1000:
        return None

    # The service allows 5000 cubic millimetres per gram.
    scaled = max(5000 * grams, length * width * height)
    step = 5000 * 500
    rounded = 500 * ((scaled + step - 1) // step)
    return rounded if rounded <= 31500 else None


def _forecasts(rng):
    # Six branches keep the same accounts across monthly reports.
    common = (1, 1, 5, 10, 15, 15, 25, 28, 30, 31, 31)
    branches = [
        [rng.choice(common) if rng.randrange(4) else rng.randint(1, 31)
         for _ in range(rng.randint(7, 14))]
        for _ in range(6)
    ]
    batches = []
    for offset in range(12):
        start = 2023 * 12 + 9 + offset  # October 2023 through September 2024
        horizon = [divmod(start + i, 12) for i in range(3)]
        for accounts in branches:
            batches.append([f"{year:04d}-{month + 1:02d}/{day:02d}"
                            for day in accounts for year, month in horizon])
    return batches


def _manifests(rng):
    # Loose parcels vary in weight and measured size. A few sealed kits
    # have fixed declared measurements, even when sent on different loads.
    cartons = ((190, 140, 45), (230, 160, 90), (280, 210, 130), (330, 260, 180),
               (400, 300, 240), (540, 360, 260), (580, 420, 320))
    kits = ((480, 190, 140, 45), (990, 230, 160, 90), (2100, 280, 210, 130),
            (3600, 330, 260, 180))
    batches = []
    for _ in range(50):
        usual = rng.choice(cartons)
        load = []
        for _ in range(rng.randint(24, 58)):
            if rng.randrange(12) == 0:
                grams, a, b, c = rng.choice(kits)
            else:
                box = usual if rng.randrange(2) else rng.choice(cartons)
                if rng.randrange(25) == 0:
                    box = (1040, 90, 90)
                a, b, c = (side + rng.randint(-2, 2) for side in box)
                density = rng.randint(40, 550)  # grams per litre
                grams = (a * b * c * density) // 1_000_000
            load.append(f"{grams}/{a}/{b}/{c}")
        batches.append(load)
    return batches


def cases(seed):
    """Generate the two applications in a fixed order from independent draws."""
    rng = Random(seed)
    yield "j-billing", billing_date, _forecasts(Random(rng.getrandbits(64)))
    yield "j-parcels", billable_grams, _manifests(Random(rng.getrandbits(64)))
