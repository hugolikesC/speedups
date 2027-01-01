"""Operator chains for the rounded sum reader."""


def examples():
    def case(body, **params):
        return f"sum({body} for x in range(n))", {"n": 37, **params}

    cap = 10**15
    return (
        # Equal priorities, explicit regrouping, unary signs and powers.
        case("19-6-2+x//3"),
        case("19-(6-2)+x//3"),
        case("x//3-6+2-3*x+x"),
        case("x//3-(6+2)-3*x+x"),
        case("x--3-+5+-2*(x//4)"),
        case("-2*-3*x**2-5*x+7-x//4"),
        # Which terms reach the numerator and divisor before rounding?
        case("(11*x-7-2*x+3)//5"),
        case("(11*x-(7-2*x)+3)//5"),
        case("3*x//5*7*2"),
        case("3*x//(5*7)*2"),
        case("3*x//5*7//2"),
        case("2*x//6*x*(x//3)-x*x+x*x"),
        # Multiplying by zero can come too late to prevent a degree error.
        case("x*x*x*x*0+x//2"),
        case("x*x*x*(x*0)+x//2"),
        case("x//2*x*x*0*x"),
        # Four factors reach the intermediate limit exactly.
        case("p*p*p*p*2*0+x//2", p=cap),
        case("p*p*p*p*(2*0)+x//2", p=cap),
        case("p*p*p*p+1-p*p*p*p+x//2", p=cap),
        case("p*p*p*p-p*p*p*p+1+x//2", p=cap),
        # Scale before or after the mixed coefficient cancels in a product.
        case("(x+x//2+1)*(p*p*p*p*(x+x//2-x*(x//2)))*0+x//2", p=cap),
        case("(x+x//2+1)*(x+x//2-x*(x//2))*p*p*p*p*0+x//2", p=cap),
        # A floor at the left end adds a level to the longest path.
        case("x//2" + "-1"*22),
        case("x//2" + "-1"*23),
        case("1-"*23 + "x//2"),
    )
