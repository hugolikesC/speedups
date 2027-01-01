//! Compile a pair of integer rules to one native loop, with no program cache.
//! The only memory operation emitted for a rule is a fixed-offset output store.
use crate::reader::{Expr, Rule, Rules, Stmt};
use cranelift_codegen::ir::{
    condcodes::IntCC,
    types::{I64, I8},
    AbiParam, Block, BlockArg, InstBuilder, MemFlagsData, UserFuncName, Value,
};
use cranelift_frontend::{FunctionBuilder, FunctionBuilderContext};
use cranelift_jit::{JITBuilder, JITModule};
use cranelift_module::{default_libcall_names, Linkage, Module};
use std::collections::BTreeMap;

type Result<T> = std::result::Result<T, String>;
type Env = BTreeMap<String, Num>;
type Entry = unsafe extern "C" fn(*mut i64, i64, i64) -> i64;

#[derive(Clone, Copy)]
struct Num {
    id: Value,
    lo: i64,
    hi: i64,
}

impl Num {
    fn unknown(id: Value) -> Self {
        Self {
            id,
            lo: i64::MIN,
            hi: i64::MAX,
        }
    }
    fn join(id: Value, x: Self, y: Self) -> Self {
        Self {
            id,
            lo: x.lo.min(y.lo),
            hi: x.hi.max(y.hi),
        }
    }
    // The product of two i64 endpoints always fits in an i128.
    fn range(self, op: &str, b: Self) -> Option<(i64, i64)> {
        let (l, h, s, t) = (self.lo as i128, self.hi as i128, b.lo as i128, b.hi as i128);
        let (lo, hi) = match op {
            "+" => (l + s, h + t),
            "-" => (l - t, h - s),
            "*" => {
                let corners = [l * s, l * t, h * s, h * t];
                (*corners.iter().min()?, *corners.iter().max()?)
            }
            _ => return None,
        };
        Some((lo.try_into().ok()?, hi.try_into().ok()?))
    }
}

struct Emit<'f, 'b> {
    b: &'f mut FunctionBuilder<'b>,
    error: Block,
    nodes: usize,
}

fn compare(op: &str) -> Option<IntCC> {
    use IntCC::*;
    Some(match op {
        "<" => SignedLessThan,
        ">" => SignedGreaterThan,
        "<=" => SignedLessThanOrEqual,
        ">=" => SignedGreaterThanOrEqual,
        "==" => Equal,
        "!=" => NotEqual,
        _ => return None,
    })
}

impl Emit<'_, '_> {
    fn const64(&mut self, x: i64) -> Num {
        Num {
            id: self.b.ins().iconst(I64, x),
            lo: x,
            hi: x,
        }
    }

    fn counted(&mut self) -> Result<()> {
        self.nodes += 1;
        if self.nodes > 4096 {
            return Err("rule too large".into());
        }
        Ok(())
    }

    fn reject(&mut self, bad: Value) {
        let next = self.b.create_block();
        self.b.ins().brif(bad, self.error, &[], next, &[]);
        self.b.switch_to_block(next);
    }

    fn math(&mut self, op: &str, a: Num, b: Num) -> Result<Num> {
        let (x, y) = (a.id, b.id);
        if let Some((lo, hi)) = a.range(op, b) {
            let id = match op {
                "+" => self.b.ins().iadd(x, y),
                "-" => self.b.ins().isub(x, y),
                "*" => self.b.ins().imul(x, y),
                _ => return Err("invalid integer operation".into()),
            };
            return Ok(Num { id, lo, hi });
        }
        let (value, overflow) = match op {
            "+" => self.b.ins().sadd_overflow(x, y),
            "-" => self.b.ins().ssub_overflow(x, y),
            "*" => self.b.ins().smul_overflow(x, y),
            "//" | "%" => return Ok(self.division(op == "%", a, b)),
            _ => return Err("expected an integer expression".into()),
        };
        self.reject(overflow);
        Ok(Num::unknown(value))
    }

    fn division(&mut self, rem: bool, a: Num, b: Num) -> Num {
        use IntCC::*;
        let (x, mut y) = (a.id, b.id);
        let (lo, hi) = if rem && b.lo > 0 {
            (0, b.hi - 1)
        } else if rem && b.hi < 0 {
            (b.lo + 1, 0)
        } else if !rem && a.lo >= 0 && b.lo > 0 {
            (a.lo / b.hi, a.hi / b.lo)
        } else {
            (i64::MIN, i64::MAX)
        };
        if b.lo == b.hi && b.lo > 0 && b.lo.count_ones() == 1 {
            let id = if rem {
                self.b.ins().band_imm_s(x, b.lo - 1)
            } else {
                self.b.ins().sshr_imm_s(x, b.lo.trailing_zeros() as i64)
            };
            return Num { id, lo, hi };
        }
        if b.lo <= 0 && b.hi >= 0 {
            let zero = self.b.ins().icmp_imm_s(Equal, y, 0);
            self.reject(zero);
        }
        if a.lo == i64::MIN && b.lo <= -1 && b.hi >= -1 {
            let min = self.b.ins().icmp_imm_s(Equal, x, i64::MIN);
            let neg = self.b.ins().icmp_imm_s(Equal, y, -1);
            let overflow = self.b.ins().band(min, neg);
            if rem {
                // MIN % -1 is exactly zero. Use divisor +1 for this one case.
                let one = self.b.ins().iconst(I64, 1);
                y = self.b.ins().select(overflow, one, y);
            } else {
                self.reject(overflow)
            }
        }
        let q = self.b.ins().sdiv(x, y);
        let same_sign = (a.lo >= 0 && b.lo > 0) || (a.hi <= 0 && b.hi < 0);
        if !rem && same_sign {
            return Num { id: q, lo, hi };
        }
        let mul = self.b.ins().imul(q, y);
        let r = self.b.ins().isub(x, mul);
        if same_sign {
            return Num { id: r, lo, hi };
        }
        // Opposite signs with a nonzero remainder need a single adjustment.
        let signs = self.b.ins().bxor(x, y);
        let diff = self.b.ins().icmp_imm_s(SignedLessThan, signs, 0);
        let nz = self.b.ins().icmp_imm_s(NotEqual, r, 0);
        let fix = self.b.ins().band(diff, nz);
        let id = if rem {
            let zero = self.b.ins().iconst(I64, 0);
            let extra = self.b.ins().select(fix, y, zero);
            self.b.ins().iadd(r, extra)
        } else {
            let adjustment = self.b.ins().uextend(I64, fix);
            self.b.ins().isub(q, adjustment)
        };
        Num { id, lo, hi }
    }

    fn split(&mut self, cond: Value) -> (Block, Block, Block) {
        let yes = self.b.create_block();
        let no = self.b.create_block();
        let join = self.b.create_block();
        self.b.ins().brif(cond, yes, &[], no, &[]);
        (yes, no, join)
    }

    fn test(&mut self, e: &Expr, env: &Env) -> Result<Value> {
        self.counted()?;
        match e {
            Expr::If(c, a, b) => {
                let cond = self.test(c, env)?;
                let (yes, no, join) = self.split(cond);
                let out = self.b.append_block_param(join, I8);
                self.b.switch_to_block(yes);
                let x = self.test(a, env)?;
                self.b.ins().jump(join, &[x.into()]);
                self.b.switch_to_block(no);
                let y = self.test(b, env)?;
                self.b.ins().jump(join, &[y.into()]);
                self.b.switch_to_block(join);
                Ok(out)
            }
            Expr::Not(arg) => {
                let val = self.test(arg, env)?;
                Ok(self.b.ins().icmp_imm_s(IntCC::Equal, val, 0))
            }
            Expr::Binary(op, a, b) if op == "and" || op == "or" => {
                let cond = self.test(a, env)?;
                let (yes, no, join) = self.split(cond);
                let skip = op == "or";
                let (short, long) = if skip { (yes, no) } else { (no, yes) };
                let out = self.b.append_block_param(join, I8);
                self.b.switch_to_block(short);
                let first = self.b.ins().iconst(I8, i64::from(skip));
                self.b.ins().jump(join, &[first.into()]);
                self.b.switch_to_block(long);
                let second = self.test(b, env)?;
                self.b.ins().jump(join, &[second.into()]);
                self.b.switch_to_block(join);
                Ok(out)
            }
            Expr::Binary(op, a, b) if compare(op).is_some() => {
                let a = self.expr(a, env)?;
                let b = self.expr(b, env)?;
                Ok(self.b.ins().icmp(compare(op).unwrap(), a.id, b.id))
            }
            _ => {
                let a = self.expr(e, env)?;
                Ok(self.b.ins().icmp_imm_s(IntCC::NotEqual, a.id, 0))
            }
        }
    }

    fn expr(&mut self, e: &Expr, env: &Env) -> Result<Num> {
        self.counted()?;
        match e {
            Expr::Var(s) => env
                .get(s)
                .copied()
                .ok_or_else(|| format!("unassigned variable {s}")),
            Expr::Int(s) => s
                .parse()
                .map(|v| self.const64(v))
                .map_err(|_| "literal out of range".into()),
            Expr::Neg(a) => {
                if let Expr::Int(digits) = a.as_ref() {
                    return format!("-{digits}")
                        .parse()
                        .map(|v| self.const64(v))
                        .map_err(|_| "literal out of range".into());
                }
                let x = self.expr(a, env)?;
                let zero = self.const64(0);
                self.math("-", zero, x)
            }
            Expr::If(c, a, b) => {
                let cond = self.test(c, env)?;
                let (yes, no, join) = self.split(cond);
                let result = self.b.append_block_param(join, I64);
                self.b.switch_to_block(yes);
                let x = self.expr(a, env)?;
                self.b.ins().jump(join, &[x.id.into()]);
                self.b.switch_to_block(no);
                let y = self.expr(b, env)?;
                self.b.ins().jump(join, &[y.id.into()]);
                self.b.switch_to_block(join);
                Ok(Num::join(result, x, y))
            }
            Expr::Binary(op, a, b) => {
                if !matches!(op.as_str(), "+" | "-" | "*" | "//" | "%") {
                    return Err("expected an integer expression".into());
                }
                let x = self.expr(a, env)?;
                let y = self.expr(b, env)?;
                self.math(op, x, y)
            }
            Expr::Not(_) => Err("expected an integer expression".into()),
        }
    }

    fn seq(&mut self, stmts: &[Stmt], mut env: Env) -> Result<Env> {
        for item in stmts {
            self.counted()?;
            match item {
                Stmt::Return(_) => return Err("return must be last".into()),
                Stmt::Set(s, rhs) => {
                    let num = self.expr(rhs, &env)?;
                    env.insert(s.clone(), num);
                    if env.len() > 96 {
                        return Err("too many names".into());
                    }
                }
                Stmt::If(c, body, fallback) => {
                    let cond = self.test(c, &env)?;
                    let (yes, no, join) = self.split(cond);
                    self.b.switch_to_block(yes);
                    let left = self.seq(body, env.clone())?;
                    // Use distinct exit blocks as the two predecessors of
                    // the merge. Finish each branch before switching away.
                    let end_left = self.b.create_block();
                    self.b.ins().jump(end_left, &[]);
                    self.b.switch_to_block(no);
                    let right = self.seq(fallback, env)?;
                    let mut args_l = Vec::<BlockArg>::new();
                    let mut args_r = Vec::<BlockArg>::new();
                    env = Env::new();
                    for (name, a) in left {
                        if let Some(b) = right.get(&name) {
                            let id = if a.id == b.id {
                                a.id
                            } else {
                                args_l.push(a.id.into());
                                args_r.push(b.id.into());
                                self.b.append_block_param(join, I64)
                            };
                            env.insert(name, Num::join(id, a, *b));
                        }
                    }
                    self.b.ins().jump(join, &args_r);
                    self.b.switch_to_block(end_left);
                    self.b.ins().jump(join, &args_l);
                    self.b.switch_to_block(join);
                }
            }
        }
        Ok(env)
    }

    fn apply(&mut self, rule: &Rule, inputs: &[Value], n: usize) -> Result<Vec<Num>> {
        let params: Env = rule
            .params
            .iter()
            .cloned()
            .zip(inputs.iter().copied().map(Num::unknown))
            .collect();
        if params.len() != inputs.len() || rule.params.len() != inputs.len() {
            return Err("bad input fields".into());
        }
        let Some((Stmt::Return(xs), body)) = rule.body.split_last() else {
            return Err("one terminal return required".into());
        };
        if xs.len() != n {
            return Err("wrong number of output fields".into());
        }
        let env = self.seq(body, params)?;
        xs.iter().map(|x| self.expr(x, &env)).collect()
    }
}

pub struct Compiled {
    module: JITModule,
    code: Entry,
    width: usize,
    work: usize,
}

impl Compiled {
    pub fn run(&self, seed: i64, ticks: i64) -> Result<Vec<i64>> {
        if !(0..=100_000_000).contains(&ticks) {
            return Err("ticks outside 0..100000000".into());
        }
        if ticks * (self.work as i64) > 25_000_000_000 {
            return Err("step size times count too large".into());
        }
        let mut out = [0i64; 16];
        // SAFETY: code was finalized for the current host with this exact
        // C signature. The module is alive and the sole pointer refers to
        // a 16-field stack array. Stores have static, checked field offsets.
        let error = unsafe { (self.code)(out.as_mut_ptr(), seed, ticks) };
        if error != 0 {
            return Err("arithmetic overflow or zero divisor".into());
        }
        Ok(out[..self.width].to_vec())
    }

    pub fn release(self) {
        // SAFETY: the entry never escapes Compiled and this consumes it.
        unsafe { self.module.free_memory() }
    }
}

pub fn compile(rules: &Rules) -> Result<Compiled> {
    let n = rules.step.params.len();
    if !(1..=16).contains(&n) {
        return Err("wrong number of fields".into());
    }
    let builder = JITBuilder::with_flags(&[("opt_level", "speed")], default_libcall_names())
        .map_err(|e| e.to_string())?;
    let mut module = JITModule::new(builder);
    let target = module.target_config();
    let mut ctx = module.make_context();
    let mut sig = module.make_signature();
    for ty in [target.pointer_type(), I64, I64] {
        sig.params.push(AbiParam::new(ty))
    }
    sig.returns.push(AbiParam::new(I64));
    let f = module
        .declare_function("evaluate", Linkage::Local, &sig)
        .map_err(|e| e.to_string())?;
    ctx.func.signature = sig;
    ctx.func.name = UserFuncName::user(0, f.as_u32());
    let mut fc = FunctionBuilderContext::new();
    let work;
    {
        let mut b = FunctionBuilder::new(&mut ctx.func, &mut fc);
        let entry = b.create_block();
        let header = b.create_block();
        let body = b.create_block();
        let done = b.create_block();
        let error = b.create_block();
        b.append_block_params_for_function_params(entry);
        b.switch_to_block(entry);
        let ptr = b.block_params(entry)[0];
        let seed = b.block_params(entry)[1];
        let ticks = b.block_params(entry)[2];
        let left = b.append_block_param(header, I64);
        let fields: Vec<_> = (0..n).map(|_| b.append_block_param(header, I64)).collect();
        let mut writer = Emit {
            b: &mut b,
            error,
            nodes: 0,
        };
        let initial = writer.apply(&rules.initial, &[seed], n)?;
        let mut start: Vec<BlockArg> = vec![ticks.into()];
        start.extend(initial.iter().map(|x| BlockArg::from(x.id)));
        writer.b.ins().jump(header, &start);
        writer.b.switch_to_block(header);
        writer.b.ins().brif(left, body, &[], done, &[]);
        writer.b.switch_to_block(body);
        let before = writer.nodes;
        let next = writer.apply(&rules.step, &fields, n)?;
        work = writer.nodes - before;
        let count = writer.b.ins().iadd_imm_s(left, -1);
        let mut args: Vec<BlockArg> = vec![count.into()];
        args.extend(next.iter().map(|x| BlockArg::from(x.id)));
        writer.b.ins().jump(header, &args);
        b.switch_to_block(done);
        for (i, x) in fields.into_iter().enumerate() {
            b.ins().store(MemFlagsData::new(), x, ptr, (i * 8) as i32);
        }
        let ok = b.ins().iconst(I64, 0);
        b.ins().return_(&[ok]);
        b.switch_to_block(error);
        let bad = b.ins().iconst(I64, 1);
        b.ins().return_(&[bad]);
        b.seal_all_blocks();
        b.finalize(target);
    }
    module
        .define_function(f, &mut ctx)
        .map_err(|e| e.to_string())?;
    module.finalize_definitions().map_err(|e| e.to_string())?;
    let addr = module.get_finalized_function(f);
    // SAFETY: the module defines this single local function with the
    // platform C ABI. The address remains valid until module.release().
    let code = unsafe { std::mem::transmute::<*const u8, Entry>(addr) };
    Ok(Compiled {
        module,
        code,
        width: n,
        work,
    })
}
