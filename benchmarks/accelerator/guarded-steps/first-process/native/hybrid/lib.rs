//! Checked first-use arithmetic. No persistent rule or result cache.
#[path = "../compiler.rs"]
mod compiler;
mod interpreter;
mod proof;
#[path = "../reader.rs"]
mod reader;

use interpreter::Interpreter;
use reader::{Expr, Rule, Rules, Stmt};

#[derive(Default, Debug, Clone, Copy)]
pub struct Work {
    pub concrete: usize,
    pub polynomial: usize,
    pub cycle: usize,
    pub native: usize,
    pub proofs: usize,
}

#[derive(Debug)]
pub struct Answer {
    pub state: Vec<i64>,
    pub work: Work,
}

fn literal(x: i64) -> Expr {
    if x < 0 {
        Expr::Neg(Box::new(Expr::Int(x.unsigned_abs().to_string())))
    } else {
        Expr::Int(x.to_string())
    }
}

// Compile only what is left. Constants here are an observed or proven state,
// never an extrapolation. Empty local environments are recreated on every tick.
fn finish(mut rules: Rules, state: &[i64], left: usize, mut work: Work) -> Result<Answer, String> {
    rules.initial = Rule {
        params: vec!["seed".into()],
        body: vec![Stmt::Return(state.iter().copied().map(literal).collect())],
    };
    let program = compiler::compile(&rules)?;
    let value = program.run(0, left as i64);
    program.release();
    work.native += left;
    Ok(Answer {
        state: value?,
        work,
    })
}

// A cheap necessary condition. Every cancellation is exact in i128. Failing
// it suppresses an expensive proof attempt. Passing it never skips a tick.
fn candidate(history: &[Vec<i64>], period: usize) -> bool {
    let end = history.len() - 1;
    let at = |k: usize, i: usize| history[end - period * k][i] as i128;
    (0..history[end].len()).all(|i| {
        at(0, i) - 5 * at(1, i) + 10 * at(2, i) - 10 * at(3, i) + 5 * at(4, i) - at(5, i) == 0
    })
}

pub fn run(input: &[u8], seed: i64, ticks: i64) -> Result<Answer, String> {
    if input.is_empty() || input.len() > 131072 || input.contains(&0) || !input.is_ascii() {
        return Err("expected 1 to 131072 bytes of ASCII without NUL".into());
    }
    if !(0..=100_000_000).contains(&ticks) {
        return Err("ticks outside 0..100000000".into());
    }
    let text = std::str::from_utf8(input).map_err(|e| e.to_string())?;
    let rules = reader::read_rules(text)?;
    let width = rules.step.params.len();
    let mut start = Interpreter::new(&rules.initial, 1, width)?;
    let mut step = Interpreter::new(&rules.step, width, width)?;
    if start.nodes + step.nodes > 4096 || ticks * (step.nodes as i64) > 25_000_000_000 {
        return Err("rule or count too large".into());
    }
    let mut state = start.run(&[seed])?;
    let mut left = ticks as usize;
    let mut work = Work::default();
    if left <= 48 {
        for _ in 0..left {
            state = step.run(&state)?
        }
        work.concrete = left;
        return Ok(Answer { state, work });
    }
    // Spend a bounded prefix on trajectory discovery. A fresh cycle anchor
    // is set at each power-of-two boundary. A match must include every field.
    let horizon = if left < 8192 {
        128
    } else if left < 100_000 {
        384
    } else if left < 3_000_000 {
        1664
    } else {
        5376
    };
    let mut cap = horizon.min((138_000 / step.nodes.max(1)).max(64));
    let mut history: Vec<Vec<i64>> = Vec::new();
    let mut leaps = 0usize;
    'phase: while left > 0 {
        history.clear();
        history.push(state.clone());
        let mut anchor = 0;
        let mut span = 1;
        loop {
            if left == 0 {
                break 'phase;
            }
            if work.concrete >= cap && left > 48 {
                return finish(rules, &state, left, work);
            }
            state = step.run(&state)?;
            work.concrete += 1;
            left -= 1;
            let d = history.len();
            if left == 0 {
                break 'phase;
            }
            if state == history[anchor] {
                let period = d - anchor;
                let end = anchor + left % period;
                work.cycle += left;
                return Ok(Answer {
                    state: history[end].clone(),
                    work,
                });
            }
            if d - anchor == span {
                anchor = d;
                span *= 2
            }
            history.push(state.clone());
            if d == 64 && work.concrete == 64 && left >= 100_000 {
                // Irregular, large second differences are a cheap signal to
                // hand off sooner. An observation can change search effort
                // but cannot justify a jump.
                let irregular = (0..width).any(|i| {
                    history
                        .windows(3)
                        .filter(|w| {
                            (w[0][i] as i128 - 2 * w[1][i] as i128 + w[2][i] as i128).abs()
                                > (1 << 19)
                        })
                        .take(16)
                        .count()
                        == 16
                });
                if irregular {
                    cap = 64
                } else {
                    cap = 5632.min((685_000 / step.nodes.max(1)).max(64))
                }
            }
            if left < 16 || work.proofs >= 32 || leaps >= 24 {
                continue;
            }
            // Check a range of block lengths immediately and after short
            // transients. Additional offsets help when a guard becomes stable.
            'probes: for degree in [2, 5] {
                for offset in [0, 7, 64, 257, 1024] {
                    if d < offset + degree || (d - offset) % degree != 0 {
                        continue;
                    }
                    let p = (d - offset) / degree;
                    if left < 2 * p {
                        continue;
                    }
                    if degree == 2 {
                        // Prefer six observations whenever the planned search
                        // window can reach them. Try a line for longer periods.
                        if offset + 5 * p <= cap {
                            continue;
                        }
                        if !(0..width).all(|i| {
                            state[i] as i128 + history[d - 2 * p][i] as i128
                                == 2 * history[d - p][i] as i128
                        }) {
                            continue;
                        }
                    } else if !candidate(&history, p) {
                        continue;
                    }
                    // Reject a redundant proposal when the block displacement
                    // is exactly the last one-tick displacement scaled by p.
                    if p > 1
                        && (0..width).all(|i| {
                            let now = state[i] as i128;
                            now - history[d - p][i] as i128
                                == p as i128 * (now - history[d - 1][i] as i128)
                        })
                    {
                        continue;
                    }
                    let samples: Vec<_> = (0..=degree)
                        .map(|i| history[offset + i * p].clone())
                        .collect();
                    work.proofs += 1;
                    let jump = if degree == 2 {
                        proof::certify_line(&rules.step, &samples, p, left / p)
                    } else {
                        proof::certify(&rules.step, &samples, p, left / p)
                    };
                    if let Some((new_state, blocks)) = jump {
                        // A very short valid jump can mask a longer cycle by
                        // repeatedly erasing the evidence for its period.
                        let worth = (left / 1024).clamp(32, 256);
                        if blocks >= 2 && (blocks * p >= worth || blocks * p == left) {
                            left -= blocks * p;
                            work.polynomial += blocks * p;
                            state = new_state;
                            leaps += 1;
                            continue 'phase;
                        }
                    }
                    if work.proofs >= 32 {
                        break 'probes;
                    }
                }
            }
        }
    }
    Ok(Answer { state, work })
}

/// Run one rule file from a foreign caller. Return the width, or a negative
/// status with no result stores. Write the tuple and then five work counters
/// (concrete, polynomial, cycle, native, proof attempts).
///
/// # Safety
/// The caller must supply a readable input of len bytes and aligned writable
/// storage for 21 i64 values. Keep the buffers disjoint and valid for the call.
#[no_mangle]
pub unsafe extern "C" fn stepfast_v1(
    text: *const u8,
    len: usize,
    seed: i64,
    ticks: i64,
    out: *mut i64,
) -> i32 {
    if text.is_null() || out.is_null() || len == 0 || len > 131072 {
        return -1;
    }
    let answer = std::panic::catch_unwind(|| {
        // SAFETY: the caller guarantees this buffer for the call.
        let raw = unsafe { std::slice::from_raw_parts(text, len) };
        run(raw, seed, ticks)
    });
    let value = match answer {
        Ok(Ok(a)) => a,
        Ok(Err(_)) => return -2,
        Err(_) => return -3,
    };
    let n = value.state.len();
    if !(1..=16).contains(&n) {
        return -3;
    }
    let w = value.work;
    // SAFETY: n <= 16 and output capacity is at least 21 by contract.
    let dest = unsafe { std::slice::from_raw_parts_mut(out, 21) };
    dest[..n].copy_from_slice(&value.state);
    dest[16..].copy_from_slice(&[
        w.concrete as i64,
        w.polynomial as i64,
        w.cycle as i64,
        w.native as i64,
        w.proofs as i64,
    ]);
    n as i32
}
