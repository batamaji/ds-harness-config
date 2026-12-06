//! `tokread` — read a file in line-numbered form, bounded to a token budget.
//!
//! Replaces the `cat file | head` / `sed -n 'a,bp'` / whole-file `read` dance with one
//! tool whose output is always bounded and always says what it left out.
#![cfg_attr(test, allow(clippy::unwrap_used, clippy::expect_used))]

use llmkit_common::{Budget, Error, Summary, looks_binary, omitted_note, split_lines};
use std::io::Write;
use std::path::PathBuf;
use std::process::ExitCode;

struct Args {
    path: PathBuf,
    budget: Budget,
    offset: usize,
    tail: Option<usize>,
    quiet: bool,
}

const DEFAULT_BUDGET_CHARS: usize = 12_000;
const DEFAULT_BUDGET_LINES: usize = 400;

impl Args {
    fn parse() -> Result<Self, Error> {
        let mut path = None;
        let mut chars = DEFAULT_BUDGET_CHARS;
        let mut lines = DEFAULT_BUDGET_LINES;
        let mut offset = 1;
        let mut tail: Option<usize> = None;
        let mut quiet = false;

        let mut it = std::env::args().skip(1);
        while let Some(arg) = it.next() {
            match arg.as_str() {
                "-h" | "--help" => {
                    print_help();
                    std::process::exit(0);
                }
                "-b" | "--budget-chars" => chars = next_value(&mut it, &arg)?,
                "-l" | "--budget-lines" => lines = next_value(&mut it, &arg)?,
                "-o" | "--offset" => offset = next_value(&mut it, &arg)?,
                "-t" | "--tail" => tail = Some(next_value(&mut it, &arg)?),
                "-q" | "--quiet" => quiet = true,
                other if other.starts_with('-') && other != "-" => {
                    return Err(Error::Usage(format!("unknown option {other} (see --help)")));
                }
                other => {
                    if path.is_some() {
                        return Err(Error::Usage(format!(
                            "unexpected extra argument {other} (one file only)"
                        )));
                    }
                    path = Some(PathBuf::from(other));
                }
            }
        }

        let path = path.ok_or_else(|| Error::Usage("missing FILE".to_string()))?;
        let budget = Budget::new(chars, lines)?;
        if tail == Some(0) {
            return Err(Error::Usage(
                "--tail 0 is meaningless; drop the flag".to_string(),
            ));
        }
        if offset == 0 {
            return Err(Error::Usage(
                "--offset is 1-based and must be >= 1".to_string(),
            ));
        }
        if tail.is_some() && offset != 1 {
            return Err(Error::Usage(
                "--tail and --offset are mutually exclusive".to_string(),
            ));
        }
        Ok(Self {
            path,
            budget,
            offset,
            tail,
            quiet,
        })
    }
}

fn next_value(it: &mut std::iter::Skip<std::env::Args>, flag: &str) -> Result<usize, Error> {
    it.next()
        .and_then(|v| v.parse().ok())
        .ok_or_else(|| Error::Usage(format!("{flag} needs a positive integer argument")))
}

fn print_help() {
    println!(
        "tokread — read a file, bounded to a token budget\n\n\
         USAGE:\n  tokread [OPTIONS] <FILE>\n\n\
         OPTIONS:\n  -b, --budget-chars <N>  max output characters [default: {DEFAULT_BUDGET_CHARS}]\n  -l, --budget-lines <N>  max output lines [default: {DEFAULT_BUDGET_LINES}]\n  -o, --offset <LINE>     start at 1-based line <LINE>\n  -t, --tail <N>          show only the last N lines (mutually exclusive with --offset)\n  -q, --quiet             no header/footer, content only (for piping)\n  -h, --help              this help\n\n\
         OUTPUT: line-numbered content, then a footer stating what was omitted.\n\
         EXIT:   0 complete · 4 truncated-but-valid · 1 error (see stderr)\n\n\
         EXAMPLES:\n  tokread big.log                          # first 12000 chars\n  tokread -o 5000 -b 20000 big.log # continue from line 5000\n  tokread -t 200 build.log         # last 200 lines only"
    );
}

struct Window<'a> {
    lines: &'a [&'a str],
    start: usize, // 0-based index of first window line
    total: usize, // total lines in file
    num_width: usize,
}

fn window<'a>(args: &Args, lines: &'a [&'a str]) -> Result<Window<'a>, Error> {
    let total = lines.len();
    let start = match args.tail {
        Some(n) if n < total => total - n,
        Some(_) => 0,
        None => {
            let s = args.offset - 1;
            if s > total {
                return Err(Error::Usage(format!(
                    "--offset {} is beyond end (file has {total} lines)",
                    args.offset
                )));
            }
            s
        }
    };
    let num_width = total.to_string().len();
    Ok(Window {
        lines,
        start,
        total,
        num_width,
    })
}

fn render_line(w: &Window, i: usize) -> String {
    let content = w.lines[i];
    let num = i + 1;
    format!("{num:>width$}\t{content}", width = w.num_width)
}

/// Print up to `budget` of `w`'s window, returning the kept/omitted/char accounting.
/// The first line is always printed (a budget too small for one line would otherwise
/// yield a silent empty window); from the second line on, a line is skipped once it
/// would exceed the char budget. A single line longer than the whole budget is
/// truncated in place rather than silently dropped.
fn print_bounded(
    w: &Window,
    budget: &Budget,
    out: &mut impl Write,
) -> Result<(usize, usize, usize), Error> {
    let window_len = w.lines.len() - w.start;
    let mut kept = 0usize;
    let mut chars = 0usize;
    let mut truncated_any = false;
    for i in w.start..w.start + window_len {
        if kept >= budget.lines {
            break;
        }
        let mut line = render_line(w, i);
        if line.len() > budget.chars {
            let cut = line
                .char_indices()
                .take(budget.chars)
                .last()
                .map(|(b, _)| b)
                .unwrap_or(line.len());
            line.truncate(cut);
            line.push_str(&format!(
                " …(line truncated, {} chars total)",
                w.lines[i].len()
            ));
            truncated_any = true;
        }
        if kept > 0 && chars + line.len() + 1 > budget.chars {
            break;
        }
        writeln!(out, "{line}")?;
        chars += line.len() + 1;
        kept += 1;
    }
    if truncated_any {
        writeln!(
            out,
            "(some line was longer than the budget and was cut; raise --budget-chars to see it whole)"
        )?;
    }
    let omitted = window_len.saturating_sub(kept);
    Ok((kept, omitted, chars))
}

fn run(args: &Args) -> Result<Summary, Error> {
    let meta = std::fs::metadata(&args.path)
        .map_err(|_| Error::NotFound(args.path.display().to_string()))?;
    if meta.is_dir() {
        return Err(Error::IsDirectory(args.path.display().to_string()));
    }
    let bytes = std::fs::read(&args.path)?;
    if looks_binary(&bytes, 8192) {
        return Err(Error::Binary(args.path.display().to_string()));
    }
    if std::str::from_utf8(&bytes).is_err() {
        return Err(Error::Usage(format!(
            "not valid UTF-8: {}",
            args.path.display()
        )));
    }
    let lines = split_lines(&bytes);
    let w = window(args, &lines)?;

    let stdout = std::io::stdout();
    let mut out = std::io::BufWriter::new(stdout.lock());

    if !args.quiet {
        let est = bytes.len().div_ceil(llmkit_common::CHARS_PER_TOKEN);
        if w.total == 0 {
            writeln!(
                out,
                "tokread {} — empty file (0 bytes, 0 lines)\n",
                args.path.display(),
            )?;
        } else {
            // The window always runs to EOF (tail/offset only raise the start), so the
            // last line number is the file's total line count.
            writeln!(
                out,
                "tokread {} — lines {}–{} of {total} ({size} bytes, ≈{est} tokens); budget {budget}\n",
                args.path.display(),
                w.start + 1,
                w.lines.len(),
                total = w.total,
                size = bytes.len(),
                est = est,
                budget = args.budget,
            )?;
        }
    }

    let (kept, omitted, kept_chars) = print_bounded(&w, &args.budget, &mut out)?;

    if !args.quiet && (omitted > 0 || w.start > 0) {
        let mut notes = Vec::new();
        if w.start > 0 {
            notes.push(format!("{} lines before window not shown", w.start));
        }
        if omitted > 0 {
            notes.push(omitted_note(omitted, kept));
        }
        writeln!(out, "\n{}", notes.join("; "))?;
    }

    out.flush()?;
    Ok(Summary {
        kept_lines: kept,
        omitted_lines: omitted,
        kept_chars,
    })
}

fn main() -> ExitCode {
    let args = match Args::parse() {
        Ok(a) => a,
        Err(e) => {
            eprintln!("tokread: {e}");
            return ExitCode::from(1);
        }
    };
    match run(&args) {
        Ok(summary) => {
            if summary.complete() {
                ExitCode::SUCCESS
            } else {
                ExitCode::from(4)
            }
        }
        Err(e) => {
            eprintln!("tokread: {e}");
            ExitCode::from(1)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn args(offset: usize, tail: Option<usize>, budget: Budget) -> Args {
        Args {
            path: PathBuf::from("x"),
            budget,
            offset,
            tail,
            quiet: true,
        }
    }

    #[test]
    fn budget_rejects_zero() {
        assert!(Budget::new(0, 10).is_err());
        assert!(Budget::new(10, 0).is_err());
    }

    #[test]
    fn window_tail_picks_last_n() {
        let lines = split_lines(b"a\nb\nc\nd");
        let w = window(&args(1, Some(2), Budget::new(1000, 100).unwrap()), &lines).unwrap();
        assert_eq!(w.start, 2);
    }

    #[test]
    fn window_tail_larger_than_file_uses_all() {
        let lines = split_lines(b"a\nb");
        let w = window(&args(1, Some(99), Budget::new(1000, 100).unwrap()), &lines).unwrap();
        assert_eq!(w.start, 0);
    }

    #[test]
    fn window_offset_beyond_end_errors() {
        let lines = split_lines(b"a\nb");
        let w = window(&args(99, None, Budget::new(1000, 100).unwrap()), &lines);
        assert!(w.is_err());
    }

    #[test]
    fn window_offset_at_end_is_empty_window() {
        let lines = split_lines(b"a\nb");
        let w = window(&args(3, None, Budget::new(1000, 100).unwrap()), &lines).unwrap();
        assert_eq!(w.start, 2);
        assert_eq!(w.lines.len() - w.start, 0);
    }

    #[test]
    fn window_offset_mid() {
        let lines = split_lines(b"a\nb\nc\nd\ne");
        let w = window(&args(3, None, Budget::new(1000, 100).unwrap()), &lines).unwrap();
        assert_eq!(w.start, 2);
    }

    #[test]
    fn split_lines_semantics() {
        assert_eq!(split_lines(b""), Vec::<&str>::new());
        assert_eq!(split_lines(b"a\n"), ["a"]);
        assert_eq!(split_lines(b"a\nb"), ["a", "b"]);
        assert_eq!(split_lines(b"a\r\nb\r\n"), ["a", "b"]);
        assert_eq!(split_lines(b"a\n\nb"), ["a", "", "b"]);
    }

    #[test]
    fn print_bounded_respects_char_budget() {
        let lines = split_lines(b"0\n1\n2\n3\n4\n5\n6\n7\n8\n9"); // 10 lines x 1 char
        let w = Window {
            lines: &lines,
            start: 0,
            total: 10,
            num_width: 2,
        };
        // rendered line = " 0\t0" (4 chars) + newline = 5; budget 12 -> 2 lines
        let budget = Budget::new(12, 100).unwrap();
        let mut buf = Vec::new();
        let (kept, omitted, chars) = print_bounded(&w, &budget, &mut buf).unwrap();
        assert_eq!(kept, 2);
        assert_eq!(omitted, 8);
        assert_eq!(chars, 10);
    }

    #[test]
    fn print_bounded_respects_line_budget() {
        let lines = split_lines(b"a\nb\nc\nd\ne");
        let w = Window {
            lines: &lines,
            start: 0,
            total: 5,
            num_width: 1,
        };
        let budget = Budget::new(10_000, 2).unwrap();
        let mut buf = Vec::new();
        let (kept, omitted, _) = print_bounded(&w, &budget, &mut buf).unwrap();
        assert_eq!(kept, 2);
        assert_eq!(omitted, 3);
    }

    #[test]
    fn print_bounded_prints_first_line_even_if_over_budget() {
        let long = vec![b'x'; 500];
        let lines = split_lines(&long);
        let w = Window {
            lines: &lines,
            start: 0,
            total: 1,
            num_width: 1,
        };
        let budget = Budget::new(10, 1).unwrap();
        let mut buf = Vec::new();
        let (kept, omitted, _) = print_bounded(&w, &budget, &mut buf).unwrap();
        assert_eq!(kept, 1);
        assert_eq!(omitted, 0);
        // the line was truncated, so the output names it
        assert!(String::from_utf8(buf).unwrap().contains("truncated"));
    }

    #[test]
    fn empty_file_yields_empty_window() {
        let lines = split_lines(b"");
        let w = window(&args(1, None, Budget::new(100, 10).unwrap()), &lines).unwrap();
        assert_eq!(w.total, 0);
        let mut buf = Vec::new();
        let (kept, omitted, chars) =
            print_bounded(&w, &Budget::new(100, 10).unwrap(), &mut buf).unwrap();
        assert_eq!((kept, omitted, chars), (0, 0, 0));
    }
}
