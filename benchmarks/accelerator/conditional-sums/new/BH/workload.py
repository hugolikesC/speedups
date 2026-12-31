"""Quote one textile event backdrop in each of n catalogue sizes."""

from random import Random


SOURCE = (
    "sum((minimum_area if area_a*x*x + area_b*x + area_c < 0 "
    "else (width + stride*x)*(height + x)) "
    "* (stock_price if band_a*x*x + band_b*x + band_c <= 0 else custom_price) "
    "+ (2*(height + x)*tape_price if wide_a*x*x + wide_b*x + wide_c > 0 else 0) "
    "for x in range(n))"
)


def generate(seed, n):
    if type(seed) is not int or type(n) is not int:
        raise TypeError("integer seed and size count required")
    if not 0 <= n <= 10**15:
        raise ValueError("size count outside supported range")
    rng = Random(seed)
    width = rng.randint(12, 17)
    height = rng.randint(15, 20)
    stride = rng.randint(1, 3)
    minimum_area = rng.choice((360, 400, 420, 480))
    narrowest = rng.randint(18, 22)
    widest = rng.randint(28, 34)
    tape_limit = rng.randint(32, 40)
    stock_price = rng.randint(16, 34)

    # W = width + stride*x and H = height + x, in decimetres.
    return {
        "n": n, "width": width, "height": height, "stride": stride,
        "minimum_area": minimum_area,
        "stock_price": stock_price,
        "custom_price": stock_price + rng.randint(4, 10),
        "tape_price": rng.randint(30, 75),
        # W*H - minimum_area
        "area_a": stride,
        "area_b": width + stride * height,
        "area_c": width * height - minimum_area,
        # (W - narrowest)*(W - widest)
        "band_a": stride * stride,
        "band_b": stride * (2 * width - narrowest - widest),
        "band_c": (width - narrowest) * (width - widest),
        # W - tape_limit
        "wide_a": 0, "wide_b": stride, "wide_c": width - tape_limit,
    }


def direct(params):
    n = params["n"]
    width, height, stride = params["width"], params["height"], params["stride"]
    minimum_area = params["minimum_area"]
    stock_price, custom_price = params["stock_price"], params["custom_price"]
    tape_price = params["tape_price"]
    area_a, area_b, area_c = params["area_a"], params["area_b"], params["area_c"]
    band_a, band_b, band_c = params["band_a"], params["band_b"], params["band_c"]
    wide_a, wide_b, wide_c = params["wide_a"], params["wide_b"], params["wide_c"]
    return sum((minimum_area if area_a*x*x + area_b*x + area_c < 0
                else (width + stride*x)*(height + x))
               * (stock_price if band_a*x*x + band_b*x + band_c <= 0 else custom_price)
               + (2*(height + x)*tape_price if wide_a*x*x + wide_b*x + wide_c > 0 else 0)
               for x in range(n))
