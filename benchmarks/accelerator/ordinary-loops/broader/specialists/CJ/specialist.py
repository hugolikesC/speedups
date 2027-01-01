"""Sum decimal digits below n in one pass over the digits of n.

Group smaller numbers by the highest place where they differ from n.
At place p = 10**k with digit d, that group uses each digit from 0
through d - 1 exactly p times. Each of the k lower positions averages
4.5 across those d*p numbers. The digit d itself stays unchanged in
exactly as many smaller numbers as the suffix below p specifies.

Count twice these contributions to keep the arithmetic integral.
"""


def total(n):
    if n < 2:
        return 0
    if n < 10:
        return n * (n - 1) // 2

    twice = 0
    suffix = 0
    place = 1
    lower_weight = 0  # Twice the average sum of the digits below this place.
    while n:
        n, digit = divmod(n, 10)
        if digit:
            twice += digit * ((lower_weight + digit - 1) * place + 2 * suffix)
            suffix += digit * place
        place *= 10
        lower_weight += 9
    return twice // 2
