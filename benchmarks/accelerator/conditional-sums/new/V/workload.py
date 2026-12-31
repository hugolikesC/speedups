"""Replacement allowance for a workshop machine under increasing use."""

from random import Random


SOURCE = (
    "sum((batches + growth*x) * (heavy if wear_a*x*x + wear_b*x + wear_c >= 0 else light)"
    " + (backed if age_a*x*x + age_b*x + age_c < 0 else full)"
    " - (credit if aid_a*x*x + aid_b*x + aid_c <= 0 else 0) for x in range(n))"
)


def generate(seed, n):
    draw = Random(seed).randrange
    batches = draw(300, 701)
    growth = draw(1, 10)
    limit = draw(20000, 42001)
    light = draw(2, 6)
    backed = draw(6000, 12001)
    first = draw(6, 19)
    last = first + draw(5, 13)
    return {
        "n": n,
        "batches": batches,
        "growth": growth,
        "wear_a": growth,
        "wear_b": 2*batches - growth,
        "wear_c": -2*limit,
        "heavy": light + draw(2, 7),
        "light": light,
        "age_a": 0,
        "age_b": 1,
        "age_c": -draw(18, 37),
        "backed": backed,
        "full": backed + draw(1500, 4501),
        "aid_a": 1,
        "aid_b": -first - last,
        "aid_c": first * last,
        "credit": draw(1000, 2501),
    }


def direct(params):
    n = params["n"]
    batches = params["batches"]
    growth = params["growth"]
    wear_a, wear_b, wear_c = params["wear_a"], params["wear_b"], params["wear_c"]
    heavy, light = params["heavy"], params["light"]
    age_a, age_b, age_c = params["age_a"], params["age_b"], params["age_c"]
    backed, full = params["backed"], params["full"]
    aid_a, aid_b, aid_c = params["aid_a"], params["aid_b"], params["aid_c"]
    credit = params["credit"]
    return sum((batches + growth*x) * (heavy if wear_a*x*x + wear_b*x + wear_c >= 0 else light)
               + (backed if age_a*x*x + age_b*x + age_c < 0 else full)
               - (credit if aid_a*x*x + aid_b*x + aid_c <= 0 else 0) for x in range(n))
