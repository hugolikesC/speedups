# Why a block can be skipped

The [engine](skip.py) takes an ordinary integer function `step` and a tuple `state`. Its specification for an unrestricted call is the final tuple produced by repeating `state = step(*state)` exactly `ticks` times. Intermediate outputs are unobservable. This is an experiment for trusted, deterministic programs, with no training, persistent cache or hidden worker.

## Example

Save [skip.py](skip.py) and the following example beside each other in ordinary Python files. Run the example using Python 3.10 or later.

~~~python
from skip import step_report


def movement(i, speed, distance, area):
    area += distance
    distance += speed
    speed += i
    return i, speed, distance, area


n = 10**15
answer = step_report(movement, (1, 0, 0, 0), n, limit=10_000)
assert answer["state"] == (1, n, n*(n-1)//2, n*(n-1)*(n-2)//6)
print(answer)
~~~

The fourth field adds every earlier distance. One tick of this process is an ordinary exact integer calculation. Two of its fields have quadratic and cubic trajectories. The engine discovers the trajectories from the first five ticks, checks the next block symbolically and evaluates the endpoint. The result includes the count of ordinary calls, symbolic probes and skipped ticks. The [development tests](check.py) use known formulas and small direct executions.

## From a conjecture to an identity

Choose a block length p. Look at six states p ticks apart, ending at the current state. If their fifth differences vanish, interpolate a vector P of polynomials of degree at most four in the block number t. The most recent state is P(0). This is only a proposal. A program can start with millions of identical steps before changing direction.

Represent the polynomial by coefficients c in the basis `P(t) = sum(c[k] * binomial(t, k))`. Every coefficient is an integer. Adding polynomials adds coefficients. A product of degrees d and e has degree at most d + e. Compute it at d + e + 1 distinct integers and take successive differences. This identifies the product exactly. Decline products above degree eight. Pascal's identity makes the coefficients of P(t + 1) equal to `c[k] + c[k+1]` with missing terms set to zero.

Starting at P(t), trace p steps with polynomial arguments. During this trace every conditional operation must admit a consecutive range of t starting at zero. On that range, require that the resulting tuple of coefficient vectors equals P(t + 1) coefficient by coefficient. If the range contains b block numbers, then the state is P(0) at the start, P(1) after one block and P(b) after b blocks by induction. The engine can skip exactly b × p ticks. It repeats discovery at the next unproved boundary or runs the remainder directly.

A separate shortcut covers exact repeated states. For a pure deterministic step, equal complete states have equal futures. If the current state was reached earlier in the same sample, the engine can use as many whole cycles as fit and pick the observed state at the final offset.

## Branches, division and exceptions

Convert each observed comparison to a nonnegative integer polynomial constraint. For example, x < y requires `y - x - 1 >= 0`. Equality of identical polynomials is true everywhere. A nonconstant difference that is zero at the start causes a decline. If a difference is nonzero, the engine can keep the same sign throughout a block range.

To prove a constraint, leave the constant coefficient untouched and discard positive higher coefficients. For nonnegative integer t each binomial basis function is nonnegative and nondecreasing. The result is a nonincreasing lower bound. If the bound holds at the final block it holds throughout the interval. Otherwise search for the first negative bound and shorten the interval. A loose bound may prevent a valid jump.

For a constant nonzero divisor, if every nonconstant coefficient is divisible by it, only the constant term contributes a remainder. Otherwise try the quotient q at zero. Let `r = x - q*y` and s be the sign of the initial divisor y. Prove `s*r >= 0` and `s*(y - r) >= 1`. These imply the sign of y stays fixed, the floor quotient is q and the remainder is r, including for negative divisors. Division by zero during a probe prevents a jump. The ordinary step raises any real exception at the corresponding tick.

## Boundaries

- Use trusted Python source. The recognised subset has a top-level plain function, one to sixteen positional integer fields, local assignment, integer arithmetic, conditionals and same-length tuple returns. The engine checks the syntax and recompiles the function for comparison against its loaded code. It never executes the contents of a source file to discover a step. The root function itself is called.
- The proof assumes standard Python integer semantics and stable code throughout the call. Input state and return values follow the integer tuple contract. Do not rely on object identity, tracing, signal handlers, monkey-patching, resource exhaustion, callback effects or mutable inputs. This is not a security boundary for untrusted code.
- Failure to establish eligibility calls the original step normally. Calls under 256 ticks take this route immediately. An eligible function receives symbolic inputs only after validation. The engine tries periods through 1,024 with a finite work budget. It can decline useful paths or spend time on a failed attempt.
- Use `run_steps` for only the final value. Use `step_report` for counts. Each recorded jump has a starting tick, block length and block count. An already observed cycle tail can be a one-block jump. `ordinary + skipped == ticks`. The `probes` field counts symbolic step evaluations separately.
- The optional `limit` caps ordinary transitions. `StepLimit` may refuse an entire remaining interval before using up that allowance. It can therefore precede an exception in the ordinary loop. It does not limit time inside a single step. Use a limit when a literal fallback would be infeasible. A call without a limit can take as long as the original loop plus discovery.
