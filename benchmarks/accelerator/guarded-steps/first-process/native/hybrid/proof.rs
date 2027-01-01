// Exact bounded skip for prevalidated integer rules. See PROOF.md.
// P(t) = sum c[k] binomial(t,k). The latest observation is at t = 0.
use crate::reader::{Expr, Rule, Stmt};

const N: usize = 5; // coefficients up to degree four
const LOW: i128 = i64::MIN as i128;
const HIGH: i128 = i64::MAX as i128;
const VISITS: usize = 262_144;

type Weights = [i128; N];
type Locals<'a> = Vec<(&'a str, Poly)>;

// All binomials are nonnegative. A negative sentinel means that an
// intermediate overflowed and that weight must not be used.
fn weights(t: usize) -> Weights {
    let mut w = [0i128; N];
    w[0] = 1;
    for k in 1..=t.min(N - 1) {
        let Some(product) = w[k - 1].checked_mul((t - (k - 1)) as i128) else {
            w[k..].fill(-1);
            break;
        };
        w[k] = product / k as i128;
    }
    w
}

// The first d+1 values determine every coefficient of a polynomial of
// known degree at most d. Do not infer degree from observations alone.
fn differences(values: &mut [i128]) -> Option<()> {
    for order in 1..values.len() {
        for j in (order..values.len()).rev() {
            values[j] = values[j].checked_sub(values[j - 1])?;
        }
    }
    Some(())
}

#[derive(Clone, Copy, PartialEq, Eq)]
struct Poly([i128; N]);

impl Poly {
    const ZERO: Self = Self([0; N]);

    fn scalar(value: i128) -> Self {
        let mut out = Self::ZERO;
        out.0[0] = value;
        out
    }

    fn degree(&self) -> usize {
        self.0.iter().rposition(|&a| a != 0).unwrap_or(0)
    }

    // Pascal's identity gives P(t+1).
    fn shifted(mut self) -> Option<Self> {
        for k in 0..N - 1 {
            self.0[k] = self.0[k].checked_add(self.0[k + 1])?;
        }
        Some(self)
    }

    fn fit(samples: &[Vec<i64>], field: usize) -> Option<Self> {
        let mut d = [0i128; N + 1];
        for (v, row) in d.iter_mut().zip(samples) {
            *v = row[field] as i128;
        }
        differences(&mut d)?;
        if d[N] != 0 {
            return None;
        }
        let mut out = Self::ZERO;
        out.0.copy_from_slice(&d[..N]);
        for _ in 0..N {
            out = out.shifted()?;
        }
        Some(out)
    }

    fn at(&self, w: &Weights) -> Option<i128> {
        let mut result = self.0[0];
        for (&c, &bin) in self.0[1..].iter().zip(&w[1..]) {
            if c != 0 {
                if bin < 0 {
                    return None;
                }
                result = result.checked_add(c.checked_mul(bin)?)?;
            }
        }
        Some(result)
    }

    fn add(mut self, other: Self) -> Option<Self> {
        for (c, x) in self.0.iter_mut().zip(other.0) {
            *c = c.checked_add(x)?;
        }
        Some(self)
    }

    fn sub(mut self, other: Self) -> Option<Self> {
        for (c, x) in self.0.iter_mut().zip(other.0) {
            *c = c.checked_sub(x)?;
        }
        Some(self)
    }

    fn scale(mut self, factor: i128) -> Option<Self> {
        for c in &mut self.0 {
            *c = c.checked_mul(factor)?;
        }
        Some(self)
    }

    fn mul(self, other: Self) -> Option<Self> {
        let a = self.degree();
        let b = other.degree();
        if a == 0 {
            return other.scale(self.0[0]);
        }
        if b == 0 {
            return self.scale(other.0[0]);
        }
        let degree = a + b;
        if degree >= N {
            return None;
        }
        let mut product = Self::ZERO;
        for j in 0..=degree {
            let w = weights(j);
            product.0[j] = self.at(&w)?.checked_mul(other.at(&w)?)?;
        }
        differences(&mut product.0[..=degree])?;
        Some(product)
    }

    // Bound every value between zero and the argument represented by w.
    // Each term lies between zero and that term at the right endpoint.
    fn inside(&self, w: &Weights, low: i128, high: i128) -> Option<bool> {
        let mut lo = self.0[0];
        let mut hi = lo;
        for (&c, &bin) in self.0[1..].iter().zip(&w[1..]) {
            if c == 0 {
                continue;
            }
            if bin < 0 {
                return None;
            }
            let term = c.checked_mul(bin)?;
            if c < 0 {
                lo = lo.checked_add(term)?;
            } else {
                hi = hi.checked_add(term)?;
            }
        }
        Some(lo >= low && hi <= high)
    }
}

struct Proof {
    blocks: usize,
    end: Weights,
    budget: usize,
}

impl Proof {
    // Shrink the common domain without ever enlarging an earlier proof.
    fn guard(&mut self, p: &Poly, low: i128, high: i128) -> Option<()> {
        if p.0[0] < low || p.0[0] > high {
            return None;
        }
        if self.blocks == 1 || p.inside(&self.end, low, high) == Some(true) {
            return Some(());
        }
        let (mut good, mut bad) = (1, self.blocks);
        while bad - good > 1 {
            let mid = good + (bad - good) / 2;
            if p.inside(&weights(mid - 1), low, high) == Some(true) {
                good = mid;
            } else {
                bad = mid;
            }
        }
        self.blocks = good;
        self.end = weights(good - 1);
        Some(())
    }

    fn integer(&mut self, p: Poly) -> Option<Poly> {
        self.guard(&p, LOW, HIGH)?;
        Some(p)
    }

    fn nonnegative(&mut self, p: Poly) -> Option<bool> {
        if p.0[0] >= 0 {
            self.guard(&p, 0, i128::MAX)?;
            Some(true)
        } else {
            self.guard(&p, i128::MIN, -1)?;
            Some(false)
        }
    }

    fn nonzero(&mut self, p: Poly) -> Option<bool> {
        match p.0[0].cmp(&0) {
            std::cmp::Ordering::Less => self.guard(&p, i128::MIN, -1)?,
            std::cmp::Ordering::Equal => self.guard(&p, 0, 0)?,
            std::cmp::Ordering::Greater => self.guard(&p, 1, i128::MAX)?,
        }
        Some(p.0[0] != 0)
    }

    fn division(&mut self, a: Poly, b: Poly, modulo: bool) -> Option<Poly> {
        let (x, y) = (a.0[0], b.0[0]);
        let mut q = Poly::scalar(x.checked_div(y)?);
        let mut r = Poly::scalar(x.checked_rem(y)?);
        if r.0[0] != 0 && (r.0[0] < 0) != (y < 0) {
            q.0[0] = q.0[0].checked_sub(1)?;
            r.0[0] = r.0[0].checked_add(y)?;
        }

        // Construct A = B*Q + R identically. For a constant denominator,
        // splitting higher coefficients can admit a nonconstant quotient.
        if b.degree() == 0 {
            for k in 1..N {
                q.0[k] = a.0[k].checked_div(y)?;
                r.0[k] = a.0[k].checked_rem(y)?;
            }
        } else {
            r = a.sub(b.scale(q.0[0])?)?;
        }
        // These inequalities also prove that B keeps its sign.
        if y > 0 {
            self.guard(&r, 0, i128::MAX)?;
            self.guard(&b.sub(r)?, 1, i128::MAX)?;
        } else {
            self.guard(&r, i128::MIN, 0)?;
            self.guard(&r.sub(b)?, 1, i128::MAX)?;
        }
        // Only the requested result must fit i64. MIN % -1 is zero.
        self.integer(if modulo { r } else { q })
    }

    fn test(&mut self, e: &Expr, env: &Locals<'_>) -> Option<bool> {
        self.budget = self.budget.checked_sub(1)?;
        match e {
            Expr::Not(arg) => Some(!self.test(arg, env)?),
            Expr::Binary(op, a, b) if op == "and" => Some(self.test(a, env)? && self.test(b, env)?),
            Expr::Binary(op, a, b) if op == "or" => Some(self.test(a, env)? || self.test(b, env)?),
            Expr::Binary(op, a, b)
                if matches!(op.as_str(), "==" | "!=" | "<" | "<=" | ">" | ">=") =>
            {
                // The difference is proof arithmetic, not an i64 operation.
                let x = self.value(a, env)?;
                let y = self.value(b, env)?;
                match op.as_str() {
                    "==" => Some(!self.nonzero(x.sub(y)?)?),
                    "!=" => self.nonzero(x.sub(y)?),
                    "<" => Some(!self.nonnegative(x.sub(y)?)?),
                    ">=" => self.nonnegative(x.sub(y)?),
                    ">" => Some(!self.nonnegative(y.sub(x)?)?),
                    "<=" => self.nonnegative(y.sub(x)?),
                    _ => None,
                }
            }
            _ => {
                let p = self.value(e, env)?;
                self.nonzero(p)
            }
        }
    }

    fn value(&mut self, e: &Expr, env: &Locals<'_>) -> Option<Poly> {
        self.budget = self.budget.checked_sub(1)?;
        match e {
            Expr::Var(name) => env.iter().find(|(n, _)| *n == name).map(|(_, p)| *p),
            Expr::Int(digits) => Some(Poly::scalar(digits.parse::<i64>().ok()? as i128)),
            Expr::Neg(inner) => {
                // A signed literal may spell i64::MIN directly.
                let p = if let Expr::Int(digits) = inner.as_ref() {
                    Poly::scalar(digits.parse::<i128>().ok()?.checked_neg()?)
                } else {
                    self.value(inner, env)?.scale(-1)?
                };
                self.integer(p)
            }
            Expr::If(c, yes, no) => {
                let arm = if self.test(c, env)? { yes } else { no };
                self.value(arm, env)
            }
            Expr::Binary(op, a, b) => {
                let x = self.value(a, env)?;
                let y = self.value(b, env)?;
                let result = match op.as_str() {
                    "+" => x.add(y)?,
                    "-" => x.sub(y)?,
                    "*" => x.mul(y)?,
                    "//" | "%" => return self.division(x, y, op == "%"),
                    _ => return None,
                };
                self.integer(result)
            }
            Expr::Not(_) => None,
        }
    }

    fn suite<'a>(&mut self, body: &'a [Stmt], env: &mut Locals<'a>) -> Option<()> {
        for stmt in body {
            match stmt {
                Stmt::Set(name, expr) => {
                    let p = self.value(expr, env)?;
                    if let Some((_, slot)) = env.iter_mut().find(|(n, _)| *n == name) {
                        *slot = p;
                    } else {
                        if env.len() >= 96 {
                            return None;
                        }
                        env.push((name.as_str(), p));
                    }
                }
                Stmt::If(cond, yes, no) => {
                    let selected = if self.test(cond, env)? { yes } else { no };
                    self.suite(selected, env)?;
                }
                Stmt::Return(_) => return None,
            }
        }
        Some(())
    }
}

/// Return (endpoint, complete additional periods) from the newest observation.
/// The caller supplies a prevalidated, pure, signed-64-bit step rule and six
/// consecutive period-spaced samples, oldest first. A refusal changes nothing.
pub fn certify(
    rule: &Rule,
    samples: &[Vec<i64>],
    period: usize,
    max_blocks: usize,
) -> Option<(Vec<i64>, usize)> {
    if samples.len() != 6 {
        return None;
    }
    check(rule, samples, period, max_blocks)
}

/// Propose a straight line through three equally spaced states. The identity,
/// arithmetic and path proof below are identical to the six-state case.
pub fn certify_line(
    rule: &Rule,
    samples: &[Vec<i64>],
    period: usize,
    max_blocks: usize,
) -> Option<(Vec<i64>, usize)> {
    if samples.len() != 3 {
        return None;
    }
    check(rule, samples, period, max_blocks)
}

fn check(
    rule: &Rule,
    samples: &[Vec<i64>],
    period: usize,
    max_blocks: usize,
) -> Option<(Vec<i64>, usize)> {
    let width = rule.params.len();
    if !(1..=16).contains(&width)
        || samples.iter().any(|s| s.len() != width)
        || period == 0
        || max_blocks == 0
        || period > VISITS / width
    {
        return None;
    }
    let (Stmt::Return(output), body) = rule.body.split_last()? else {
        return None;
    };
    if output.len() != width {
        return None;
    }

    let blocks = max_blocks.min(usize::MAX / period);
    let mut proof = Proof {
        blocks,
        end: weights(blocks - 1),
        budget: VISITS,
    };
    let mut start = [Poly::ZERO; 16];
    for (i, field) in start[..width].iter_mut().enumerate() {
        if samples.len() == 3 {
            let x = samples[2][i] as i128;
            let y = samples[1][i] as i128;
            if x - y != y - samples[0][i] as i128 {
                return None;
            }
            *field = Poly([x, x - y, 0, 0, 0]);
        } else {
            *field = Poly::fit(samples, i)?;
        }
        proof.integer(*field)?;
    }

    let mut state = start;
    let mut env = Locals::with_capacity(width + 8);
    for _ in 0..period {
        env.clear();
        env.extend(
            rule.params
                .iter()
                .map(String::as_str)
                .zip(state[..width].iter().copied()),
        );
        proof.suite(body, &mut env)?;
        // All return expressions see the same environment, including swaps.
        for (slot, term) in state.iter_mut().zip(output) {
            *slot = proof.value(term, &env)?;
        }
    }
    for i in 0..width {
        if state[i] != start[i].shifted()? {
            return None;
        }
    }
    let endpoint = state[..width]
        .iter()
        .map(|p| i64::try_from(p.at(&proof.end)?).ok())
        .collect::<Option<Vec<_>>>()?;
    Some((endpoint, proof.blocks))
}
