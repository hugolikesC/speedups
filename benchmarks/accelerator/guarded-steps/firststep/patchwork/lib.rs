//! FirstStep with certified skips over repeated byte sequences.
#![deny(unsafe_op_in_unsafe_fn)]
#![cfg_attr(test, allow(dead_code))]

#[path = "../segments/floors.rs"]
mod floors;
#[path = "../segments/gaps.rs"]
mod gaps;
#[path = "../../first-process/native/hybrid/interpreter.rs"]
mod interpreter;
#[path = "../segments/invariants.rs"]
mod invariants;
mod pieces;
mod stitch;
#[path = "../segments/wraps.rs"]
mod wraps;
mod projected {
    include!(env!("PROJECTION"));
    pub fn mask(rule: &Rule) -> Option<u16> {
        Some(Projection::new(rule)?.counters)
    }
}
mod proof {
    include!("../../first-process/native/hybrid/proof.rs");
    include!("../motifs/motif.rs");
}
#[path = "../skips/reset.rs"]
mod reset;
#[path = "../skips/sieve.rs"]
mod sieve;

mod reader {
    #![allow(dead_code)]
    use crate::stepfast;
    include!("../../first-process/native/reader.rs");
    include!("../../first-process/native/hybrid/binding/ordinary/command/lower.rs");
    include!("../../bytes/scan.rs");
}

mod compiler {
    include!(env!("SHARED_COMPILER"));
    include!("../segments/kernel.rs");
    include!(env!("BYTE_JIT"));
}

mod stepfast {
    use crate::{compiler, floors, interpreter, projected, proof, reader};
    include!(env!("RANGE_DRIVER"));
}

mod tables {
    include!(env!("BYTE_TABLES"));
}

type Values = [i64; 24];
include!(env!("RESULT_FIELDS"));

#[cfg(not(any(test, command)))]
mod module {
    use super::evaluate;
    include!(env!("PYTHON_BRIDGE"));
}

#[cfg(command)]
include!("../skips/command.rs");

// An input prefix can expose a fixed state. Verify every possible successor,
// including all arithmetic checks, before discarding even one unread byte.
// There is no loop index or other hidden input in the restricted byte rule.
fn fixed(state: &mut Vec<i64>, engine: &mut interpreter::Interpreter) -> bool {
    for byte in 0..=255 {
        state.push(byte);
        let trial = engine.run(state);
        state.pop();
        if trial.as_ref().ok() != Some(state) {
            return false;
        }
    }
    true
}

fn bytes(scan: &mut reader::Scan, input: &[u8], out: &mut Values) -> Option<Vec<i64>> {
    let width = scan.initial.len();
    let mut engine = interpreter::Interpreter::new(&scan.step, width + 1, width).ok()?;
    if input.len() > 100_000_000 || engine.nodes * input.len() > 25_000_000_000 {
        return None;
    }
    let n = input.len();
    if let Some(jump) = stitch::attempt(scan, input, &mut engine) {
        let rest = &input[jump.seen + jump.skipped..];
        out[18] = if jump.jumps == 1 { 62 } else { 63 };
        out[19] = jump.seen as i64;
        out[21] = jump.skipped as i64;
        out[23] = jump.jumps as i64;
        if rest.len() <= 2048 {
            out[19] += rest.len() as i64;
            return stitch::advance(&mut engine, jump.state, rest);
        }
        scan.initial = jump.state;
        out[22] = rest.len() as i64;
        return compiler::native(scan, rest).ok();
    }
    if n >= 16_384 {
        if let Some((result, how)) = tables::try_run(scan, input, &mut engine) {
            let (tag, rows) = how.split_once('-')?;
            let count = rows.parse::<i64>().ok()?;
            if !(1..=8).contains(&count) {
                return None;
            }
            out[18] = count
                + match tag {
                    "table" => 10,
                    "sparse" => 20,
                    "reset" => 30,
                    "gap" => 50,
                    _ => return None,
                };
            out[20] = n as i64;
            return Some(result);
        }
    }

    // A failed filter never returns a partial stream. All skipped inputs
    // leave every state field unchanged, regardless of which prefix ran.
    let kept = sieve::select(scan, input);
    let data = kept.as_deref().unwrap_or(input);
    out[21] = (n - data.len()) as i64;
    out[18] = if kept.is_some() {
        9
    } else if n <= 256 {
        2
    } else {
        3
    };

    let mut done = 0;
    let mut state = scan.initial.clone();
    if data.len() <= 256 {
        for &byte in data {
            state.push(i64::from(byte));
            state = engine.run(&state).ok()?;
        }
        out[19] = data.len() as i64;
        return Some(state);
    }
    // A failed attempt still completes a real prefix. Resume the exact
    // checked native loop at this state, never recompute the prefix.
    if kept.is_none() && n >= 65_536 && engine.nodes <= 128 {
        for target in [128, 1024, 2048] {
            // This hint changes how much to probe. Only fixed() can prove a skip.
            let mut changes = 0;
            for &byte in &data[done..target] {
                state.push(i64::from(byte));
                let next = engine.run(&state).ok()?;
                state.pop();
                changes += usize::from(next != state);
                state = next;
            }
            let window = target - done;
            done = target;
            // A state guard can be active on every byte of a short
            // prefix and then fall silent once a threshold is crossed.
            if changes * 4 > window
                && (done >= 1024 || !matches!(scan.step.body.first(), Some(reader::Stmt::If(..))))
            {
                break;
            }
            if fixed(&mut state, &mut engine) {
                out[18] = 8;
                out[19] = done as i64;
                out[21] = (n - done) as i64;
                return Some(state);
            }
        }
    }
    scan.initial = state;
    out[19] = done as i64;
    out[22] = (data.len() - done) as i64;
    compiler::native(scan, &data[done..]).ok()
}

fn evaluate(mode: u32, source: &[u8], name: &[u8], args: &[i64], data: &[u8]) -> Option<Values> {
    if source.is_empty()
        || source.len() > 131072
        || source.iter().any(|&b| !matches!(b, 9 | 10 | 13 | 32..=126))
        || name.len() > 128
        || !name.is_ascii()
        || args.len() > 16
    {
        return None;
    }
    let mut out = [0; 24];
    let function = std::str::from_utf8(name).ok()?;
    match mode {
        0 => {
            let r = reader::solve(source, function, args).ok()?;
            packed(&mut out, &r.value)?;
            out[18] = 1 + r.work.strategy;
            work(&mut out, r.work);
        }
        1 if args.len() == 1 => {
            let mut scan = reader::scan(source, function, args[0]).ok()?;
            let state = bytes(&mut scan, data, &mut out)?;
            packed(&mut out, &scan.result(&state).ok()?)?;
        }
        2 if args.len() == 2 => {
            let r = stepfast::run(source, args[0], args[1]).ok()?;
            record(&mut out, &r.state, true)?;
            out[18] = r.work.strategy;
            work(&mut out, r.work);
        }
        _ => return None,
    }
    Some(out)
}
