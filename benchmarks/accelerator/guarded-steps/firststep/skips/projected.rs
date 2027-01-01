//! Exact periodic control with independent additive counters.
//!
//! Remove a field from the cycle key only if its old value is read solely in
//! its own outermost addition or subtraction, at most once per tick. Ordinary
//! reads anywhere else retain that field, including reads in conditions,
//! nested expressions, dead assignments, other deltas and return values.
//! Consequently the retained transition is closed even through local aliases.
//!
//! If the retained state repeats, all local calculations, branch choices and
//! exceptions of one observed period repeat exactly, except for those isolated
//! additions. Each such result is a returned field, so its observed value is
//! available for every phase. Check the last translated copy of *each* phase,
//! including any partial period. All earlier copies lie between two checked
//! endpoints because the displacement per period is constant.

use crate::interpreter::Interpreter;
use crate::reader::{Expr, Rule, Stmt};

type Mask = u16;

struct Scan<'a> {
    params: &'a [String],
    keep: Mask,
}

impl Scan<'_> {
    fn field(&self, name: &str) -> Option<usize> {
        self.params.iter().position(|p| p == name)
    }

    fn read(&mut self, e: &Expr) {
        match e {
            Expr::Int(_) => {}
            Expr::Var(name) => {
                if let Some(i) = self.field(name) {
                    self.keep |= 1 << i;
                }
            }
            Expr::Neg(x) | Expr::Not(x) => self.read(x),
            Expr::Binary(_, x, y) => {
                self.read(x);
                self.read(y);
            }
            Expr::If(test, yes, no) => {
                self.read(test);
                self.read(yes);
                self.read(no);
            }
        }
    }

    // "prior" is the union of earlier updates on paths reaching this point.
    // A second update could overflow and then cancel before the tick ends.
    fn assign(&mut self, i: usize, e: &Expr, prior: Mask) -> Mask {
        let bit = 1 << i;
        let name = &self.params[i];
        let delta = match e {
            Expr::Var(s) if s == name => return prior,
            Expr::If(test, yes, no) => {
                self.read(test);
                let a = self.assign(i, yes, prior);
                let b = self.assign(i, no, prior);
                return a | b;
            }
            Expr::Binary(op, a, b)
                if (op == "+" || op == "-") && matches!(&**a, Expr::Var(s) if s == name) =>
            {
                b
            }
            Expr::Binary(op, a, b) if op == "+" && matches!(&**b, Expr::Var(s) if s == name) => a,
            _ => {
                self.keep |= bit;
                self.read(e);
                return prior;
            }
        };
        self.read(delta);
        self.keep |= prior & bit;
        prior | bit
    }

    fn suite(&mut self, body: &[Stmt], mut updated: Mask) -> Option<Mask> {
        for stmt in body {
            match stmt {
                Stmt::Set(key, e) => {
                    if let Some(i) = self.field(key) {
                        updated = self.assign(i, e, updated);
                    } else {
                        self.read(e);
                    }
                }
                Stmt::If(test, yes, no) => {
                    self.read(test);
                    let a = self.suite(yes, updated)?;
                    let b = self.suite(no, updated)?;
                    updated = a | b;
                }
                Stmt::Return(_) => return None,
            }
        }
        Some(updated)
    }
}

struct Projection {
    width: usize,
    counters: Mask,
}

impl Projection {
    fn new(rule: &Rule) -> Option<Self> {
        let width = rule.params.len();
        let (Stmt::Return(values), body) = rule.body.split_last()? else {
            return None;
        };
        if !(1..=16).contains(&width) || values.len() != width {
            return None;
        }
        let mut scan = Scan {
            params: &rule.params,
            keep: 0,
        };
        let mut updated = scan.suite(body, 0)?;
        for (i, e) in values.iter().enumerate() {
            updated = scan.assign(i, e, updated);
        }
        let counters = updated & !scan.keep;
        (counters != 0).then_some(Self { width, counters })
    }

    fn finish(&self, history: &[Vec<i64>], left: usize) -> Option<Vec<i64>> {
        let (now, previous) = history.split_last()?;
        if left == 0 || history.iter().any(|s| s.len() != self.width) {
            return None;
        }
        // Equality is exact. No hash or inferred period licenses a jump.
        let start = previous.iter().rposition(|s| {
            (0..self.width).all(|i| self.counters & (1 << i) != 0 || s[i] == now[i])
        })?;
        let cycle = &history[start + 1..];
        let full = i128::try_from(left / cycle.len()).ok()?;
        let tail = left % cycle.len();
        let last = if tail == 0 { cycle.len() - 1 } else { tail - 1 };
        let mut answer = cycle[last].clone();

        for i in 0..self.width {
            if self.counters & (1 << i) == 0 {
                continue;
            }
            let drift = i128::from(now[i]) - i128::from(history[start][i]);
            if drift == 0 {
                continue;
            }
            let shift = full.checked_mul(drift)?;
            // The observed copy is numbered zero. The first "tail" rows
            // occur one more time than the remaining rows.
            let extra = if tail == 0 {
                shift
            } else {
                shift.checked_add(drift)?
            };
            for (j, row) in cycle.iter().enumerate() {
                let offset = if j < tail { extra } else { shift };
                let translated = i128::from(row[i]).checked_add(offset)?;
                let value = i64::try_from(translated).ok()?;
                if j == last {
                    answer[i] = value;
                }
            }
        }
        Some(answer)
    }
}

/// Prefer this entry when ordinary execution already saves states. Supply
/// consecutive validated ticks through and including the current state,
/// with no jump across the history. On success all "left" ticks are proven.
/// Probe at geometric checkpoints and once before the compilation cutoff.
#[allow(dead_code)]
pub fn from_history(rule: &Rule, history: &[Vec<i64>], left: usize) -> Option<Vec<i64>> {
    if history.len() < 2 || left == 0 {
        return None;
    }
    Projection::new(rule)?.finish(history, left)
}

/// Standalone alternative for a validated rule and its matching interpreter.
/// Return the final state and concrete prefix length. None leaves the input
/// state untouched. The caller must handle all errors through its normal path.
#[allow(dead_code)]
pub fn jump(
    rule: &Rule,
    state: &[i64],
    left: usize,
    step: &mut Interpreter,
) -> Option<(Vec<i64>, usize)> {
    if left < 512 || state.len() != rule.params.len() {
        return None;
    }
    let plan = Projection::new(rule)?;
    let limit = (left / 4).min(8192).min(196608 / step.nodes.max(1));
    let mut history = Vec::with_capacity(limit.min(128) + 1);
    history.push(state.to_vec());
    for done in 1..=limit {
        let next = step.run(history.last()?).ok()?;
        history.push(next);
        if done.is_power_of_two() || done == limit {
            if let Some(answer) = plan.finish(&history, left - done) {
                return Some((answer, done));
            }
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::{from_history, jump, Interpreter, Projection, Rule};
    use crate::reader::read_rules;

    fn rule(args: &str, body: &str) -> Rule {
        let zeroes = vec!["0"; args.split(',').count()].join(",");
        let text = format!(
            "def initial(seed):\n    return {zeroes},\ndef step({args}):\n    {}\n",
            body.replace('\n', "\n    ")
        );
        read_rules(&text).unwrap().step
    }

    #[test]
    fn transient_then_period_with_two_counters() {
        let rule = rule(
            "p,previous,total,changes",
            "if p < 29:\n    total += p - 7\n    flag = 1\nelse:\n    flag = 0\nif previous != flag:\n    changes += 1\nreturn (p+13)%257,flag,total,changes",
        );
        let mut vm = Interpreter::new(&rule, 4, 4).unwrap();
        let start = [20, 0, -4, 7];
        let mut exact = start;
        for _ in 0..8003 {
            let [p, previous, total, changes] = exact;
            let flag = i64::from(p < 29);
            let add = if flag == 1 { p - 7 } else { 0 };
            exact = [
                (p + 13) % 257,
                flag,
                total + add,
                changes + i64::from(previous != flag),
            ];
        }
        let (got, done) = jump(&rule, &start, 8003, &mut vm).unwrap();
        assert_eq!(got.as_slice(), &exact);
        assert_eq!(done, 512);
    }

    #[test]
    fn all_tail_lengths_and_signed_local_deltas() {
        let rule = rule(
            "p,x,y",
            "delta = p // 2 - 2\nif p == 2:\n    x += 9\nelse:\n    x -= 1\nreturn (p+1)%5,x,delta+y",
        );
        let mut vm = Interpreter::new(&rule, 3, 3).unwrap();
        let mut history = vec![vec![0, 10, 0]];
        for _ in 0..5 {
            let next = vm.run(history.last().unwrap()).unwrap();
            history.push(next);
        }
        let mut exact = history.last().unwrap().clone();
        for left in 1..=37 {
            exact = vm.run(&exact).unwrap();
            assert_eq!(from_history(&rule, &history, left).unwrap(), exact);
        }
    }

    #[test]
    fn peak_between_safe_endpoints_is_rejected() {
        let plus = rule(
            "p,c",
            "if p == 0:\n    c += 7\nelse:\n    c -= 6\nreturn 1-p,c",
        );
        let max = i64::MAX;
        let h = [vec![0, max - 7], vec![1, max], vec![0, max - 6]];
        // Net +1 still fits, but the first half of the next cycle does not.
        assert!(from_history(&plus, &h, 2).is_none());

        let minus = rule("p,c", "return 1-p, c + 6 if p == 0 else c - 7");
        let min = i64::MIN;
        let h = [vec![0, min + 1], vec![1, min + 7], vec![0, min]];
        // A one-tick tail never evaluates the second, overflowing update.
        assert_eq!(from_history(&minus, &h, 1), Some(vec![1, min + 6]));
        assert!(from_history(&minus, &h, 2).is_none());
    }

    #[test]
    fn reads_and_hidden_intermediates_prevent_projection() {
        for body in [
            "x += 7\nx -= 6\nreturn x,",
            "x = (x + 7) - 6\nreturn x,",
            "x += 1\nreturn x+1,",
            "temp = 1 // (x-9)\nx += 1\nreturn x,",
            "if x < 9:\n    x += 1\nreturn x,",
            "x += 1 if x != 4 else 2\nreturn x,",
            "return x+x,",
        ] {
            assert!(Projection::new(&rule("x", body)).is_none(), "{body}");
        }
        let swap = rule("x,y", "x += 1\nreturn y,x");
        assert!(Projection::new(&swap).is_none());
    }

    #[test]
    fn failed_probe_preserves_real_input_and_scratch_is_reusable() {
        let rule = rule(
            "phase,c",
            "d = 9 // (phase-1)\nphase += 1\nc += d\nreturn phase,c",
        );
        let mut vm = Interpreter::new(&rule, 2, 2).unwrap();
        let start = [0, 0];
        assert!(jump(&rule, &start, 4096, &mut vm).is_none());
        assert_eq!(vm.run(&start).unwrap(), vec![1, -9]);
    }
}
