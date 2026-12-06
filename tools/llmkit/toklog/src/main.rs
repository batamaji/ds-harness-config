//! `toklog` — compact reports over DSH session logs (`session.v4.jsonl.zstd`).
//!
//! Two subcommands:
//!
//! * `toklog list [PATH]` — one line per session: date, workdir, turns, bash calls,
//!   decompressed size, biggest single result.
//! * `toklog session <PATH>` — per-tool usage table plus the largest results with
//!   previews, so a fresh session can see what burned tokens without reading the log.
//!
//! PATH may be a session dir, a workspace dir, the sessions root, or a single
//! `.jsonl.zstd` file. Output is plain text, column-aligned, sized to fit a context
//! window: `--limit` and `--top` bound both.
#![cfg_attr(test, allow(clippy::unwrap_used, clippy::expect_used))]

use llmkit_common::{CHARS_PER_TOKEN, Error};
use serde_json::Value;
use std::collections::HashMap;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::ExitCode;

const DEFAULT_LIMIT: usize = 20;
const DEFAULT_TOP: usize = 8;

struct Args {
    command: Command,
    limit: usize,
    top: usize,
}

enum Command {
    List(Option<PathBuf>),
    Session(PathBuf),
    Help,
}

impl Args {
    fn parse() -> Result<Self, Error> {
        let argv: Vec<String> = std::env::args().skip(1).collect();
        let mut command = None;
        let mut limit = DEFAULT_LIMIT;
        let mut top = DEFAULT_TOP;
        let mut i = 0;
        while i < argv.len() {
            let consumed = match argv[i].as_str() {
                "-h" | "--help" => {
                    command = Some(Command::Help);
                    0
                }
                "--limit" => {
                    limit = value(&argv, i + 1, "--limit")?;
                    1
                }
                "--top" => {
                    top = value(&argv, i + 1, "--top")?;
                    1
                }
                "list" | "session" => {
                    if command.is_some() {
                        return Err(Error::Usage(
                            "only one subcommand (list|session)".to_string(),
                        ));
                    }
                    let sub = argv[i].clone();
                    let (path, extra) = if i + 1 < argv.len() && !argv[i + 1].starts_with('-') {
                        (Some(PathBuf::from(&argv[i + 1])), 1)
                    } else {
                        (None, 0)
                    };
                    command = Some(match sub.as_str() {
                        "list" => Command::List(path),
                        _ => match path {
                            Some(p) => Command::Session(p),
                            None => {
                                return Err(Error::Usage(
                                    "session needs a PATH argument".to_string(),
                                ));
                            }
                        },
                    });
                    extra
                }
                other if other.starts_with('-') => {
                    return Err(Error::Usage(format!("unknown option {other} (see --help)")));
                }
                other => {
                    return Err(Error::Usage(format!(
                        "unknown subcommand {other} (list|session; see --help)"
                    )));
                }
            };
            i += 1 + consumed;
        }
        let command = command.unwrap_or(Command::Help);
        Ok(Self {
            command,
            limit,
            top,
        })
    }
}

fn value(argv: &[String], i: usize, flag: &str) -> Result<usize, Error> {
    let Some(raw) = argv.get(i) else {
        return Err(Error::Usage(format!("{flag} needs an argument")));
    };
    raw.parse()
        .map_err(|_| Error::Usage(format!("{flag} needs a positive integer")))
}

fn print_help() {
    println!(
        "toklog — token-usage reports over DSH session logs\n\n\
         USAGE:\n  toklog list [PATH]            one line per session\n  toklog session <PATH>  per-tool usage + largest results\n\n\
         PATH: session dir, workspace dir, the sessions root, or a .jsonl.zstd file.\n\
         Defaults to ~/.dsh/sessions.\n\n\
         OPTIONS:\n  --limit <N>   max sessions in list output [default: {DEFAULT_LIMIT}]\n  --top <N>     max rows in the largest-results table [default: {DEFAULT_TOP}]\n  -h, --help      this help\n\n\
         EXIT: 0 ok · 1 error · 2 nothing found\n\n\
         EXAMPLES:\n  toklog list\n  toklog session ~/.dsh/sessions/--home-sharaf-ds-harness-config--/session-b8198d56-…\n  toklog list --limit 50"
    );
}

/// One decoded session log.
struct Session {
    dir_name: String,
    id: Option<String>,
    cwd: Option<String>,
    created_ms: Option<u64>,
    model: Option<String>,
    turns: usize,
    by_tool: HashMap<String, ToolStats>,
    largest: Vec<(u64, String, String)>, // (result_bytes, tool, preview)
    event_types: HashMap<String, u64>,
    decompressed: u64,
}

#[derive(Default)]
struct ToolStats {
    calls: u64,
    args: u64,
    results: u64,
    sizes: Vec<u64>,
}

fn default_sessions_root() -> PathBuf {
    let home = std::env::var_os("HOME")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("/"));
    home.join(".dsh/sessions")
}

fn expand(path: Option<PathBuf>) -> Result<PathBuf, Error> {
    Ok(path.unwrap_or_else(default_sessions_root))
}

fn p_name(p: &Path) -> String {
    p.file_name()
        .map(|s| s.to_string_lossy().into_owned())
        .unwrap_or_default()
}

fn find_logs(path: &Path) -> Result<Vec<(String, PathBuf)>, Error> {
    let meta = std::fs::metadata(path).map_err(|_| Error::NotFound(path.display().to_string()))?;
    let mut out = Vec::new();
    if meta.is_file() {
        let is_log = p_name(path).ends_with(".jsonl.zstd");
        if is_log {
            let label = path
                .parent()
                .and_then(|p| p.file_name())
                .map(|s| s.to_string_lossy().into_owned())
                .unwrap_or_else(|| "?".into());
            out.push((label, path.to_path_buf()));
        }
        return Ok(out);
    }
    let mut stack = vec![path.to_path_buf()];
    while let Some(dir) = stack.pop() {
        let Ok(entries) = std::fs::read_dir(&dir) else {
            continue;
        };
        for entry in entries.flatten() {
            let p = entry.path();
            if p.is_dir() {
                stack.push(p);
            } else if p_name(&p).ends_with(".jsonl.zstd") {
                let label = p
                    .parent()
                    .and_then(|d| d.file_name())
                    .map(|s| s.to_string_lossy().into_owned())
                    .unwrap_or_else(|| p.display().to_string());
                out.push((label, p));
            }
        }
    }
    Ok(out)
}

fn decode(path: &Path) -> Result<Vec<u8>, Error> {
    let bytes = std::fs::read(path)?;
    zstd::decode_all(&bytes[..]).map_err(|e| {
        Error::Io(std::io::Error::new(
            std::io::ErrorKind::InvalidData,
            e.to_string(),
        ))
    })
}

fn content_text(content: &Value) -> String {
    match content {
        Value::Array(items) => items
            .iter()
            .filter_map(|c| c.get("text").and_then(Value::as_str))
            .collect::<Vec<_>>()
            .join(""),
        Value::String(s) => s.clone(),
        other => other.to_string(),
    }
}

fn parse_session(label: &str, path: &Path) -> Result<Session, Error> {
    let raw = decode(path)?;
    let mut s = Session {
        dir_name: label.to_string(),
        id: None,
        cwd: None,
        created_ms: None,
        model: None,
        turns: 0,
        by_tool: HashMap::new(),
        largest: Vec::new(),
        event_types: HashMap::new(),
        decompressed: raw.len() as u64,
    };
    let call_names: HashMap<String, String> = scan_call_names(&raw);
    for line in raw.split(|&b| b == b'\n') {
        if line.is_empty() {
            continue;
        }
        let Ok(v) = serde_json::from_slice::<Value>(line) else {
            continue;
        };
        let t = v.get("type").and_then(Value::as_str).unwrap_or("?");
        *s.event_types.entry(t.to_string()).or_insert(0) += 1;
        match t {
            "session" => {
                s.id = v.get("id").and_then(Value::as_str).map(String::from);
                s.cwd = v.get("cwd").and_then(Value::as_str).map(String::from);
                s.created_ms = v.get("createdAt").and_then(Value::as_u64);
            }
            "turn/start" => s.turns += 1,
            "request/context" => {
                s.model = v
                    .get("data")
                    .and_then(|d| d.get("model"))
                    .and_then(Value::as_str)
                    .map(String::from);
            }
            "tool/call" => {
                let d = v.get("data");
                let Some(name) = d.and_then(|d| d.get("name")).and_then(Value::as_str) else {
                    continue;
                };
                let args = d
                    .and_then(|d| d.get("arguments"))
                    .map(content_text)
                    .unwrap_or_default();
                let st = s.by_tool.entry(name.to_string()).or_default();
                st.calls += 1;
                st.args += args.chars().count() as u64;
            }
            "tool/result" => {
                let d = v.get("data");
                let Some(call_id) = d
                    .and_then(|d| d.get("message"))
                    .and_then(|m| m.get("toolCallId"))
                    .and_then(Value::as_str)
                else {
                    continue;
                };
                let text = d
                    .and_then(|d| d.get("message"))
                    .and_then(|m| m.get("content"))
                    .map(content_text)
                    .unwrap_or_default();
                let name = call_names
                    .get(call_id)
                    .cloned()
                    .unwrap_or_else(|| "?".into());
                let st = s.by_tool.entry(name.clone()).or_default();
                st.results += 1;
                st.sizes.push(text.len() as u64);
                s.largest.push((
                    text.len() as u64,
                    name,
                    text.replace(|c: char| c.is_whitespace(), " "),
                ));
            }
            _ => {}
        }
    }
    s.largest.sort_by_key(|l| std::cmp::Reverse(l.0));
    Ok(s)
}

/// callId -> tool name, one pass over the file (call events precede results).
fn scan_call_names(raw: &[u8]) -> HashMap<String, String> {
    let mut out = HashMap::new();
    for line in raw.split(|&b| b == b'\n') {
        if line.is_empty() {
            continue;
        }
        let Ok(v) = serde_json::from_slice::<Value>(line) else {
            continue;
        };
        if v.get("type").and_then(Value::as_str) == Some("tool/call") {
            let d = v.get("data");
            let Some(cid) = d.and_then(|d| d.get("callId")).and_then(Value::as_str) else {
                continue;
            };
            let name = d
                .and_then(|d| d.get("name"))
                .and_then(Value::as_str)
                .unwrap_or("?");
            out.insert(cid.to_string(), name.to_string());
        }
    }
    out
}

fn fmt_bytes(n: u64) -> String {
    const KB: u64 = 1024;
    const MB: u64 = KB * 1024;
    if n >= MB {
        format!("{:.1}M", n as f64 / MB as f64)
    } else if n >= KB {
        format!("{:.1}K", n as f64 / KB as f64)
    } else {
        format!("{n}B")
    }
}

fn fmt_ms(ms: Option<u64>) -> String {
    let Some(ms) = ms else {
        return "?".into();
    };
    let secs = ms / 1000;
    // civil-from-days (Hinnant), UTC
    let days = secs.div_euclid(86400);
    let rem = secs.rem_euclid(86400);
    let (h, m) = (rem / 3600, (rem % 3600) / 60);
    let z = days + 719_468;
    let era = z.div_euclid(146_097);
    let doe = z.rem_euclid(146_097);
    let yoe = (doe - doe / 1460 + doe / 36_524 - doe / 146_096) / 365;
    let y = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let mo = if mp < 10 { mp + 3 } else { mp - 9 };
    let y = if mo <= 2 { y + 1 } else { y };
    format!("{y:04}-{mo:02}-{d:02} {h:02}:{m:02}Z")
}

fn p90(sizes: &[u64]) -> u64 {
    if sizes.is_empty() {
        return 0;
    }
    let mut v = sizes.to_vec();
    v.sort_unstable();
    v[(v.len() as f64 * 0.9).ceil() as usize - 1].min(v[v.len() - 1])
}

fn print_list(out: &mut impl Write, sessions: &[Session], limit: usize) -> Result<(), Error> {
    let mut order: Vec<usize> = (0..sessions.len()).collect();
    order.sort_by(|&a, &b| sessions[b].created_ms.cmp(&sessions[a].created_ms));
    if sessions.len() > limit {
        writeln!(
            out,
            "{} sessions found; showing {limit} most recent first (raise --limit to see more)",
            sessions.len()
        )?;
    }
    for &i in order.iter().take(limit) {
        let s = &sessions[i];
        let bash = s.by_tool.get("bash").map(|t| t.calls).unwrap_or(0);
        let biggest = s
            .largest
            .first()
            .map(|(n, _, _)| fmt_bytes(*n))
            .unwrap_or_else(|| "-".into());
        let workdir = s
            .cwd
            .as_deref()
            .and_then(|c| c.rsplit('/').next())
            .unwrap_or("?");
        let label = s
            .dir_name
            .strip_prefix("session-")
            .unwrap_or(&s.dir_name)
            .get(..8)
            .unwrap_or(&s.dir_name);
        writeln!(
            out,
            "{}  {}  {}  turns={:<4} bash={:<4} {}  biggest={}",
            fmt_ms(s.created_ms),
            label,
            workdir,
            s.turns,
            bash,
            fmt_bytes(s.decompressed),
            biggest,
        )?;
    }
    Ok(())
}

fn print_session(out: &mut impl Write, s: &Session, top: usize) -> Result<(), Error> {
    let total_calls: u64 = s.by_tool.values().map(|t| t.calls).sum();
    let total_res: u64 = s
        .by_tool
        .values()
        .map(|t| t.sizes.iter().sum::<u64>())
        .sum();
    writeln!(
        out,
        "{}  created {}  cwd {}  model {}  events {}  turns {}  decompressed {}",
        s.dir_name,
        fmt_ms(s.created_ms),
        s.cwd.as_deref().unwrap_or("?"),
        s.model.as_deref().unwrap_or("?"),
        s.event_types.values().sum::<u64>(),
        s.turns,
        fmt_bytes(s.decompressed),
    )?;
    let mut tools: Vec<_> = s.by_tool.iter().collect();
    tools.sort_by(|a, b| {
        b.1.sizes
            .iter()
            .sum::<u64>()
            .cmp(&a.1.sizes.iter().sum::<u64>())
    });
    writeln!(out)?;
    writeln!(
        out,
        "{:<28} {:>6} {:>9} {:>9} {:>8} {:>8}  {:>9}",
        "tool", "calls", "args", "results", "avg", "p90", "est-tok"
    )?;
    for (name, st) in &tools {
        let res: u64 = st.sizes.iter().sum();
        let avg = if st.sizes.is_empty() {
            0
        } else {
            res / st.sizes.len() as u64
        };
        let est = (name.chars().count() as u64 + res + st.args + st.calls * 40)
            .div_ceil(CHARS_PER_TOKEN as u64);
        writeln!(
            out,
            "{:<28} {:>6} {:>9} {:>9} {:>8} {:>8}  {:>9}",
            name,
            st.calls,
            fmt_bytes(st.args),
            fmt_bytes(res),
            fmt_bytes(avg),
            fmt_bytes(p90(&st.sizes)),
            est,
        )?;
    }
    let total_est = (total_res + total_calls * 40).div_ceil(CHARS_PER_TOKEN as u64);
    writeln!(
        out,
        "{:<28} {:>6} {:>9} {:>9} {:>8} {:>8}  {:>9}",
        "TOTAL",
        total_calls,
        "-",
        fmt_bytes(total_res),
        "-",
        "-",
        total_est,
    )?;

    if !s.largest.is_empty() {
        writeln!(out)?;
        writeln!(
            out,
            "largest results: (tool · bytes · preview) — what filled the context"
        )?;
        for (size, name, preview) in s.largest.iter().take(top) {
            let prev: String = preview.chars().take(96).collect();
            writeln!(out, "{}  {}  {}", fmt_bytes(*size), name, prev)?;
        }
        if s.largest.len() > top {
            writeln!(out, "… {} more (raise --top)", s.largest.len() - top)?;
        }
    }
    Ok(())
}

fn run(args: &Args) -> Result<(), Error> {
    let stdout = std::io::stdout();
    let mut out = std::io::BufWriter::new(stdout.lock());
    let found = match &args.command {
        Command::Help => {
            print_help();
            return Ok(());
        }
        Command::List(p) => {
            let root = expand(p.clone())?;
            find_logs(&root)?
        }
        Command::Session(p) => {
            let logs = find_logs(p)?;
            if logs.len() != 1 {
                return Err(Error::Usage(format!(
                    "expected exactly one session log under {}, found {}",
                    p.display(),
                    logs.len()
                )));
            }
            logs
        }
    };
    if found.is_empty() {
        eprintln!("toklog: no session logs found (expected *.jsonl.zstd)");
        return Err(Error::NotFound("no logs".into()));
    }
    let mut sessions = Vec::new();
    for (label, path) in &found {
        match parse_session(label, path) {
            Ok(s) => sessions.push(s),
            Err(e) => eprintln!("toklog: skipped {label}: {e}"),
        }
    }
    if sessions.is_empty() {
        eprintln!("toklog: no session logs decoded");
        return Err(Error::NotFound("no logs".into()));
    }
    match &args.command {
        Command::List(_) => {
            print_list(&mut out, &sessions, args.limit)?;
        }
        Command::Session(_) => print_session(&mut out, &sessions[0], args.top)?,
        Command::Help => {}
    }
    out.flush()?;
    Ok(())
}

fn main() -> ExitCode {
    let args = match Args::parse() {
        Ok(a) => a,
        Err(e) => {
            eprintln!("toklog: {e}");
            return ExitCode::from(1);
        }
    };
    match run(&args) {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("toklog: {e}");
            if let Error::NotFound(_) = e {
                ExitCode::from(2)
            } else {
                ExitCode::from(1)
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fmt_bytes_units() {
        assert_eq!(fmt_bytes(500), "500B");
        assert_eq!(fmt_bytes(2048), "2.0K");
        assert_eq!(fmt_bytes(1_500_000), "1.4M");
        assert_eq!(fmt_bytes(0), "0B");
    }

    #[test]
    fn p90_empty_and_sorted() {
        assert_eq!(p90(&[]), 0);
        let mut v: Vec<u64> = (1..=100).collect();
        v.reverse();
        assert_eq!(p90(&v), 90);
    }

    #[test]
    fn civil_from_days_known_date() {
        // 2026-01-01 00:00:00 UTC
        let ms = 1_767_225_600_000;
        assert_eq!(fmt_ms(Some(ms)), "2026-01-01 00:00Z");
        // 1970-01-01
        assert_eq!(fmt_ms(Some(0)), "1970-01-01 00:00Z");
    }

    #[test]
    fn content_text_variants() {
        let arr = serde_json::json!([{"type":"text","text":"a"},{"type":"text","text":"b"}]);
        assert_eq!(content_text(&arr), "ab");
        let s = serde_json::json!("plain");
        assert_eq!(content_text(&s), "plain");
    }

    fn write_log(dir: &str, raw: &str) -> std::path::PathBuf {
        let dir = std::env::temp_dir().join(dir);
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("session.v4.jsonl.zstd");
        std::fs::write(&path, zstd::encode_all(raw.as_bytes(), 3).unwrap()).unwrap();
        path
    }

    #[test]
    fn scan_call_names_from_raw() {
        let raw = concat!(
            r#"{"type":"tool/call","data":{"callId":"c1","name":"bash","arguments":"{}"}}"#,
            "\n",
            r#"{"type":"tool/call","data":{"callId":"c2","name":"read","arguments":"{}"}}"#,
            "\n",
            r#"{"type":"other","data":{}}"#,
            "\n"
        );
        let m = scan_call_names(raw.as_bytes());
        assert_eq!(m.get("c1").map(String::as_str), Some("bash"));
        assert_eq!(m.get("c2").map(String::as_str), Some("read"));
        assert_eq!(m.len(), 2);
    }

    #[test]
    fn parse_session_end_to_end() {
        let lines = [
            r#"{"type":"session","id":"session-test","cwd":"/w","createdAt":1767225600000}"#,
            r#"{"type":"turn/start","seq":1,"time":1,"data":{"turn":1}}"#,
            r#"{"type":"request/context","seq":2,"time":1,"data":{"model":"deepseek-flash","contextWindow":1000000}}"#,
            r#"{"type":"tool/call","seq":3,"time":1,"data":{"turn":1,"step":1,"callId":"c1","name":"bash","arguments":"{\"command\":\"ls\"}"}}"#,
            r#"{"type":"tool/result","seq":4,"time":1,"data":{"turn":1,"step":1,"message":{"role":"tool","toolCallId":"c1","content":[{"type":"text","text":"total 42"}]}}}"#,
        ];
        let raw = lines.join("\n");
        let path = write_log("toklog-test", &raw);
        let s = parse_session("session-test", &path).unwrap();
        assert_eq!(s.turns, 1);
        assert_eq!(s.model.as_deref(), Some("deepseek-flash"));
        assert_eq!(s.cwd.as_deref(), Some("/w"));
        let bash = &s.by_tool["bash"];
        assert_eq!(bash.calls, 1);
        assert_eq!(bash.sizes, vec![8]);
        assert_eq!(s.largest[0].1, "bash");
    }

    #[test]
    fn parse_session_skips_malformed_lines() {
        let raw = "not json\n\
                   {\"type\":\"turn/start\",\"data\":{\"turn\":1}}\n\
                   [1,2\n\
                   {\"type\":\"turn/start\",\"data\":{\"turn\":2}}\n";
        let path = write_log("toklog-test-bad", raw);
        let s = parse_session("bad", &path).unwrap();
        assert_eq!(s.turns, 2);
    }

    #[test]
    fn find_logs_missing_path_errors() {
        assert!(find_logs(Path::new("/nonexistent-toklog-path")).is_err());
    }

    #[test]
    fn find_logs_recurses_into_session_dirs() {
        let dir = std::env::temp_dir().join("toklog-test-find");
        let session = dir.join("ws--session-abc12345");
        std::fs::create_dir_all(&session).unwrap();
        std::fs::write(session.join("session.v4.jsonl.zstd"), b"junk").unwrap();
        std::fs::write(dir.join("session-abc12345.jsonl.zstd"), b"junk").unwrap();
        let found = find_logs(&dir).unwrap();
        assert_eq!(found.len(), 2);
        std::fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn parse_session_handles_result_without_call_id() {
        // Deliberately malformed JSON (one unclosed brace): must be skipped, not fatal.
        let raw = r#"{"type":"tool/result","data":{"message":{"content":"orphan"}}"#;
        let path = write_log("toklog-test-orphan", raw);
        let s = parse_session("orphan", &path).unwrap();
        assert!(s.by_tool.is_empty());
    }
}
