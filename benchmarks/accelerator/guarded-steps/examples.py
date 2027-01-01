"""Small checks that exercise the skip rules independently of the study programs."""


def cubic(x, speed, distance, area):
    area += distance
    distance += speed
    speed += x
    return x, speed, distance, area


def bands(i, mark, tally):
    if i < mark:
        tally += i*i
    elif i == mark:
        tally -= 13
    else:
        tally += i
    return i+1, mark, tally


def stripe(i, charge, k):
    if i % 7 == 3:
        charge += i//7
    else:
        charge -= i
    return i+1, charge, k


def hidden(i, charge, k):
    if (i-k)*(i-k-2) <= 0 and i != k+1:
        charge += 600
    elif i >= 0 or i > -20:
        charge += 2
    return i+1, charge, k


def signed(i, n, total):
    total += 57 // (i+n) if i != -n else 0
    total += 33 % (i+n) if i != -n else 1
    return i+1, n, total


def reversed_divisor(i, step, total):
    total += (i-100001)//-9 + (i-100001) % -9
    return i+step, step, total


def counter(i, total):
    if (i-50003) or not i:
        total += 2
    else:
        total -= 100
    return i+1, total


def reflected(i, total):
    if -3999 <= -i <= 9:
        total -= 1
    if 9001 < i < 17001:
        total += 7
    return i+1, total


def cycle(i, phase):
    if i == 20:
        return 10, phase
    return i+1, phase


def drop(i, total):
    total += 91//(50037-i)
    return i+1, total


def oscillate(k, x, total):
    if k > 0:
        x += k
    k = -k
    return k, x, total+x


def rollback(x, count, flag):
    if flag < 2:
        return x+3, count+x, 3
    return x-2, count-x, 1


def abrupt(i, sum1, sum2, sum3, sum4):
    sum1 += 1
    sum2 += sum1
    sum3 += sum2
    sum4 += sum3
    if sum4 > 50000000000000:
        sum3 = -sum3
    return i+1, sum1, sum2, sum3, sum4


def factorial(i, total):
    if i >= 512:
        return i+1, total
    return i+1, total*(i+1)


def drift(x, y):
    return x+1, y+x


def change(i, total, flag):
    if i == 99:
        flag += 1
    if flag:
        total += 7
    return i+1, total, flag


def top(i, leaves, twigs, seeds, shade):
    return i+1, leaves+1, twigs+leaves, seeds+twigs, shade+seeds


def reverse_test(x, t):
    if 3000 >= x:
        t += 2
    if 512 > x:
        t -= 3
    if 1512 != x and 3003 == x:
        t *= 7
    if 5000 <= x:
        t += 1
    return x+1, t


def cyclic_stock(a, b, total):
    if a >= 13:
        return 1, b+1, total-b
    return a+1, b, total+b


def linear_floor(n, total):
    return n+1, total+(n+13)//3+(n-17) % 5


def declining(p, x, y):
    x = (x*7+3) % 100003
    return p+1, x, y+x


def ring(x):
    return x*3 % 257,


def saw(x, y):
    if x+1 == 7:
        return 0, y+12
    return x+1, y-23


def simultaneous(x, y):
    return -y, x


def sparse_sign(i, x):
    if (i-13111)*(i-32921)*(i-98603) < 0:
        x += 3
    return i+1, x


def divs(i, a):
    return i+1, a + (2*i+3)//(i+9) + (2*i+3) % (i+9)


def identity(i, n):
    if i-i == 0 and i+i == 2*i:
        n += 10
    return i+1, n


CASES = (
    (cubic, (4, -7, 13, 1)), (bands, (-77, 1003, 89)), (stripe, (-5, 2, 4)),
    (hidden, (-3, 9093, 12567)), (signed, (-21, -23223, 17)),
    (reversed_divisor, (-7, 2, 1)), (counter, (2, 9)), (reflected, (-12000, 5)),
    (cycle, (0, 71)), (oscillate, (-2, 4, 9)), (rollback, (-6, 4, 0)),
    (abrupt, (-6, 4, 0, 6, 5)), (factorial, (5, 1)), (drift, (-10, -123)),
    (change, (-700, 8, 0)), (top, (0, 0, 0, 0, 0)), (reverse_test, (-3, 4)),
    (cyclic_stock, (0, 8, -20)), (linear_floor, (12, 8)),
    (declining, (0, 800, -15)), (simultaneous, (-14, 9)),
    (sparse_sign, (-2, 7)), (divs, (-7, 11)), (identity, (-393, 0)),
)
