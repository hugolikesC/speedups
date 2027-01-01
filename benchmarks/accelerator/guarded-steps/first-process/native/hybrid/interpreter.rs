//! A short checked interpreter for the first few steps. It also validates
//! variables and types on both sides of every branch before any execution.
use crate::reader::{Expr, Rule, Stmt};
use std::collections::{BTreeMap, BTreeSet};

type Result<T> = std::result::Result<T, String>;
type Names = BTreeSet<String>;
#[derive(Clone, Copy)]
enum Arithmetic {
    Add,
    Sub,
    Mul,
    Div,
    Mod,
    Eq,
    Ne,
    Lt,
    Le,
    Gt,
    Ge,
}
#[derive(Clone, Copy)]
enum Op {
    Literal(i64),
    Load(usize),
    Save(usize),
    Binary(Arithmetic),
    Neg,
    Not,
    Jump(usize),
    Zero(usize),
}

fn apply(op: Arithmetic, x: i64, y: i64) -> Option<i64> {
    use Arithmetic::*;
    match op {
        Add => x.checked_add(y),
        Sub => x.checked_sub(y),
        Mul => x.checked_mul(y),
        Div => {
            let q = x.checked_div(y)?;
            let correct = (x < 0) != (y < 0) && x % y != 0;
            q.checked_sub(i64::from(correct))
        }
        Mod => {
            if y == -1 {
                return Some(0);
            }
            let r = x.checked_rem(y)?;
            if r != 0 && (r < 0) != (y < 0) {
                r.checked_add(y)
            } else {
                Some(r)
            }
        }
        Eq => Some(i64::from(x == y)),
        Ne => Some(i64::from(x != y)),
        Lt => Some(i64::from(x < y)),
        Le => Some(i64::from(x <= y)),
        Gt => Some(i64::from(x > y)),
        Ge => Some(i64::from(x >= y)),
    }
}

struct Builder {
    code: Vec<Op>,
    slots: BTreeMap<String, usize>,
    nodes: usize,
}

impl Builder {
    fn count(&mut self) -> Result<()> {
        self.nodes += 1;
        if self.nodes > 4096 {
            return Err("rule too large".into());
        }
        Ok(())
    }
    fn branch(&mut self, conditional: bool) -> usize {
        let i = self.code.len();
        self.code.push(if conditional {
            Op::Zero(0)
        } else {
            Op::Jump(0)
        });
        i
    }
    fn patch(&mut self, index: usize) {
        let end = self.code.len();
        self.code[index] = match self.code[index] {
            Op::Zero(_) => Op::Zero(end),
            Op::Jump(_) => Op::Jump(end),
            _ => unreachable!(),
        };
    }

    fn test(&mut self, e: &Expr, env: &Names) -> Result<()> {
        use Arithmetic::*;
        self.count()?;
        match e {
            Expr::Not(x) => {
                self.test(x, env)?;
                self.code.push(Op::Not)
            }
            Expr::If(c, x, y) => {
                self.test(c, env)?;
                let a = self.branch(true);
                self.test(x, env)?;
                let b = self.branch(false);
                self.patch(a);
                self.test(y, env)?;
                self.patch(b);
            }
            Expr::Binary(op, x, y) if op == "and" || op == "or" => {
                self.test(x, env)?;
                let a = self.branch(true);
                if op == "and" {
                    self.test(y, env)?
                } else {
                    self.code.push(Op::Literal(1))
                }
                let b = self.branch(false);
                self.patch(a);
                if op == "and" {
                    self.code.push(Op::Literal(0))
                } else {
                    self.test(y, env)?
                }
                self.patch(b);
            }
            Expr::Binary(op, x, y)
                if matches!(op.as_str(), "==" | "!=" | "<" | ">" | "<=" | ">=") =>
            {
                self.expr(x, env)?;
                self.expr(y, env)?;
                let calc = match op.as_str() {
                    "==" => Eq,
                    "!=" => Ne,
                    "<" => Lt,
                    "<=" => Le,
                    ">" => Gt,
                    ">=" => Ge,
                    _ => unreachable!(),
                };
                self.code.push(Op::Binary(calc));
            }
            _ => self.expr(e, env)?,
        }
        Ok(())
    }

    fn number(&mut self, text: &str) -> Result<()> {
        let v = text
            .parse::<i64>()
            .map_err(|_| "integer literal out of range")?;
        self.code.push(Op::Literal(v));
        Ok(())
    }
    fn expr(&mut self, e: &Expr, env: &Names) -> Result<()> {
        self.count()?;
        match e {
            Expr::Int(s) => self.number(s)?,
            Expr::Var(s) => {
                if !env.contains(s) {
                    return Err(format!("unassigned variable {s}"));
                }
                self.code.push(Op::Load(self.slots[s]));
            }
            Expr::Neg(x) => {
                if let Expr::Int(v) = x.as_ref() {
                    self.number(&format!("-{v}"))?;
                } else {
                    self.expr(x, env)?;
                    self.code.push(Op::Neg)
                }
            }
            Expr::Binary(op, x, y) => {
                use Arithmetic::*;
                let calc = match op.as_str() {
                    "+" => Add,
                    "-" => Sub,
                    "*" => Mul,
                    "//" => Div,
                    "%" => Mod,
                    _ => return Err("integer expression required".into()),
                };
                self.expr(x, env)?;
                self.expr(y, env)?;
                self.code.push(Op::Binary(calc));
            }
            Expr::If(c, x, y) => {
                self.test(c, env)?;
                let a = self.branch(true);
                self.expr(x, env)?;
                let b = self.branch(false);
                self.patch(a);
                self.expr(y, env)?;
                self.patch(b);
            }
            Expr::Not(_) => return Err("integer expression required".into()),
        }
        Ok(())
    }
    fn suite(&mut self, stmts: &[Stmt], env: &mut Names) -> Result<()> {
        for s in stmts {
            self.count()?;
            match s {
                Stmt::Set(k, e) => {
                    self.expr(e, env)?;
                    let next = self.slots.len();
                    let idx = *self.slots.entry(k.clone()).or_insert(next);
                    if idx >= 96 {
                        return Err("too many variables".into());
                    }
                    self.code.push(Op::Save(idx));
                    env.insert(k.clone());
                }
                Stmt::If(c, a, b) => {
                    self.test(c, env)?;
                    let left = self.branch(true);
                    let mut yes = env.clone();
                    self.suite(a, &mut yes)?;
                    let right = self.branch(false);
                    self.patch(left);
                    self.suite(b, env)?;
                    self.patch(right);
                    env.retain(|k| yes.contains(k));
                }
                Stmt::Return(_) => return Err("return must be last".into()),
            }
        }
        Ok(())
    }
}

pub struct Interpreter {
    code: Vec<Op>,
    locals: Vec<i64>,
    stack: Vec<i64>,
    n: usize,
    pub nodes: usize,
}

impl Interpreter {
    pub fn new(rule: &Rule, arity: usize, n: usize) -> Result<Self> {
        let mut b = Builder {
            code: Vec::new(),
            slots: BTreeMap::new(),
            nodes: 0,
        };
        if !(1..=16).contains(&n) || rule.params.len() != arity {
            return Err("wrong arity".into());
        }
        for (i, k) in rule.params.iter().enumerate() {
            b.slots.insert(k.clone(), i);
        }
        if b.slots.len() != arity {
            return Err("duplicate parameter".into());
        }
        let Some((Stmt::Return(out), body)) = rule.body.split_last() else {
            return Err("one final return required".into());
        };
        if out.len() != n {
            return Err("return width".into());
        }
        let mut env = rule.params.iter().cloned().collect();
        b.suite(body, &mut env)?;
        for expr in out {
            b.expr(expr, &env)?
        }
        Ok(Self {
            code: b.code,
            locals: vec![0; b.slots.len()],
            stack: Vec::with_capacity(32),
            n,
            nodes: b.nodes,
        })
    }

    pub fn run(&mut self, state: &[i64]) -> Result<Vec<i64>> {
        self.locals[..state.len()].copy_from_slice(state);
        let stack = &mut self.stack;
        stack.clear();
        let mut pc = 0;
        while pc < self.code.len() {
            let instruction = self.code[pc];
            pc += 1;
            match instruction {
                Op::Load(j) => stack.push(self.locals[j]),
                Op::Save(j) => self.locals[j] = stack.pop().unwrap(),
                Op::Literal(x) => stack.push(x),
                Op::Neg => {
                    let x = stack.pop().unwrap();
                    stack.push(x.checked_neg().ok_or("integer overflow")?);
                }
                Op::Not => {
                    let x = stack.pop().unwrap();
                    stack.push(i64::from(x == 0));
                }
                Op::Binary(op) => {
                    let y = stack.pop().unwrap();
                    let x = stack.pop().unwrap();
                    stack.push(apply(op, x, y).ok_or("integer overflow or zero divisor")?);
                }
                Op::Jump(j) => pc = j,
                Op::Zero(j) => {
                    if stack.pop().unwrap() == 0 {
                        pc = j
                    }
                }
            }
        }
        if stack.len() != self.n {
            return Err("internal return mismatch".into());
        }
        Ok(stack.clone())
    }
}
