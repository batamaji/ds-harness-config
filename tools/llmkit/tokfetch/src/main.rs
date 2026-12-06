//! `tokfetch` — fetch a URL and print budgeted text.
//!
//! Replaces `web_fetch`-style full-page dumps: HTML is converted to markdown, output
//! is bounded by a char budget, and everything dropped is named. Also works on plain
//! text, JSON, and API responses.
#![cfg_attr(test, allow(clippy::unwrap_used, clippy::expect_used))]

use llmkit_common::{Budget, Error, Summary};
use std::io::Write;
use std::process::ExitCode;
use std::time::Duration;

struct Args {
    url: String,
    budget: Budget,
    from: Option<usize>, // char offset into the converted text
    no_markdown: bool,
    timeout: Duration,
    headers: Vec<(String, String)>,
}

const DEFAULT_BUDGET_CHARS: usize = 12_000;
const DEFAULT_TIMEOUT: Duration = Duration::from_secs(20);
const MAX_DOWNLOAD: usize = 2_000_000;

impl Args {
    fn parse() -> Result<Self, Error> {
        let mut url = None;
        let mut chars = DEFAULT_BUDGET_CHARS;
        let mut from: Option<usize> = None;
        let mut no_markdown = false;
        let mut timeout_secs = DEFAULT_TIMEOUT.as_secs() as usize;
        let mut headers: Vec<(String, String)> = Vec::new();

        let mut it = std::env::args().skip(1);
        while let Some(arg) = it.next() {
            match arg.as_str() {
                "-h" | "--help" => {
                    print_help();
                    std::process::exit(0);
                }
                "-b" | "--budget-chars" => chars = next(&mut it, &arg)?,
                "-f" | "--from" => from = Some(next(&mut it, &arg)?),
                "-m" | "--no-markdown" => no_markdown = true,
                "-T" | "--timeout" => timeout_secs = next(&mut it, &arg)?,
                "-H" | "--header" => {
                    let h = it
                        .next()
                        .ok_or_else(|| Error::Usage("--header needs a value".to_string()))?;
                    let (k, v) = h
                        .split_once(':')
                        .ok_or_else(|| Error::Usage("--header must be Name: value".to_string()))?;
                    headers.push((k.trim().to_string(), v.trim().to_string()));
                }
                other if other.starts_with('-') && other != "-" => {
                    return Err(Error::Usage(format!("unknown option {other} (see --help)")));
                }
                other => {
                    if url.is_some() {
                        return Err(Error::Usage(format!("unexpected extra argument {other}")));
                    }
                    url = Some(other.to_string());
                }
            }
        }
        let url = url.ok_or_else(|| Error::Usage("missing URL".to_string()))?;
        if !url.starts_with("http://") && !url.starts_with("https://") {
            return Err(Error::Usage("only http(s) URLs are supported".to_string()));
        }
        if timeout_secs == 0 {
            return Err(Error::Usage("--timeout must be >= 1 second".to_string()));
        }
        Ok(Self {
            url,
            budget: Budget::new(chars, usize::MAX)?,
            from,
            no_markdown,
            timeout: Duration::from_secs(timeout_secs as u64),
            headers,
        })
    }
}

fn next(it: &mut std::iter::Skip<std::env::Args>, flag: &str) -> Result<usize, Error> {
    it.next()
        .and_then(|v| v.parse().ok())
        .ok_or_else(|| Error::Usage(format!("{flag} needs a non-negative integer")))
}

fn print_help() {
    println!(
        "tokfetch — fetch a URL, print budgeted text\n\n\
         USAGE:\n  tokfetch [OPTIONS] <URL>\n\n\
         OPTIONS:\n  -b, --budget-chars <N>  max output characters [default: {DEFAULT_BUDGET_CHARS}]\n  -f, --from <CHAR>     start at char offset N of the converted text\n  -m, --no-markdown       keep raw text for non-HTML (skip markdown conversion)\n  -T, --timeout <SECS>    request timeout [default: 20]\n  -H, --header <N: V>     extra request header (repeatable)\n  -h, --help              this help\n\n\
         HTML is converted to markdown; code blocks are kept (they are usually the\n\
         useful part). Output ends with a footer naming what was omitted.\n\
         EXIT:   0 complete · 4 truncated-but-valid · 1 error · 3 fetch failed\n\n\
         EXAMPLES:\n  tokfetch https://example.com/docs\n  tokfetch -b 30000 -f 12000 https://example.com/docs   # continue reading\n  tokfetch -m https://api.example.com/v1/status"
    );
}

/// Convert an HTML body to plain text via html2text at an effectively unlimited width
/// (we do our own wrapping-free rendering for the model), then collapse blank runs.
fn html_to_markdown(html: &str) -> Result<String, Error> {
    let text = html2text::from_read(std::io::Cursor::new(html.as_bytes()), 1_000_000)
        .map_err(|e| Error::Usage(format!("HTML to text conversion failed: {e}")))?;
    // Collapse runs of 3+ newlines to 2 for compactness.
    let mut out = String::with_capacity(text.len());
    let mut blanks = 0usize;
    for line in text.split_inclusive('\n') {
        if line.trim().is_empty() {
            blanks += 1;
            if blanks <= 2 {
                out.push('\n');
            }
        } else {
            blanks = 0;
            out.push_str(line);
        }
    }
    Ok(out)
}

fn is_html(content_type: &str, body: &str) -> bool {
    if content_type.contains("html") {
        return true;
    }
    let head = body
        .chars()
        .take(256)
        .collect::<String>()
        .trim_start()
        .to_ascii_lowercase();
    head.starts_with("<!doctype html") || head.starts_with("<html")
}

fn preview(s: &str, n: usize) -> String {
    let p: String = s.chars().take(n).collect();
    if p.chars().count() < s.chars().count() {
        p + "…"
    } else {
        p
    }
}

fn run(args: &Args) -> Result<(Summary, bool), Error> {
    let agent = ureq::Agent::new_with_config(
        ureq::Agent::config_builder()
            .timeout_per_call(Some(args.timeout))
            .http_status_as_error(false)
            .build(),
    );
    let mut req = agent.get(&args.url);
    for (k, v) in &args.headers {
        req = req.header(k.as_str(), v.as_str());
    }
    let res = req.call().map_err(|e| Error::FetchFailed {
        url: args.url.clone(),
        status: e.to_string(),
    })?;
    let status = res.status().as_u16();
    let content_type = res
        .headers()
        .get("content-type")
        .and_then(|h| h.to_str().ok())
        .map(|s| s.to_ascii_lowercase())
        .unwrap_or_default();
    let bytes = res
        .into_body()
        .into_with_config()
        .limit(MAX_DOWNLOAD as u64)
        .read_to_vec()
        .map_err(|e| Error::FetchFailed {
            url: args.url.clone(),
            status: e.to_string(),
        })?;
    let n = bytes.len();
    if n == MAX_DOWNLOAD {
        eprintln!("tokfetch: warning: response truncated at {MAX_DOWNLOAD} bytes; page continues");
    }

    let raw = String::from_utf8_lossy(&bytes).into_owned();
    if !(200..300).contains(&status) {
        let flat = raw.replace(|c: char| c.is_whitespace(), " ");
        eprintln!(
            "tokfetch: HTTP {status} for {} ({} bytes of error body)",
            args.url,
            raw.len()
        );
        if !flat.is_empty() {
            eprintln!("  {}", preview(&flat, 200));
        }
        return Err(Error::FetchFailed {
            url: args.url.clone(),
            status: status.to_string(),
        });
    }

    let text = if !args.no_markdown && is_html(&content_type, &raw) {
        html_to_markdown(&raw)?
    } else {
        raw
    };

    let stdout = std::io::stdout();
    let mut out = std::io::BufWriter::new(stdout.lock());
    let total_chars = text.chars().count();
    let from = args.from.unwrap_or(0);
    if from > total_chars {
        return Err(Error::Usage(format!(
            "--from {from} is beyond end (text has {total_chars} chars)"
        )));
    }
    let window: String = text.chars().skip(from).take(args.budget.chars).collect();
    let kept_chars = window.chars().count();
    let omitted_chars = total_chars - from - kept_chars;

    let first_line = text.lines().next().unwrap_or("");
    writeln!(
        out,
        "tokfetch {}  [{} · {} bytes · converted {} chars · ≈{} tokens]\n",
        args.url,
        if content_type.is_empty() {
            "no content-type"
        } else {
            &content_type
        },
        n,
        total_chars,
        total_chars.div_ceil(llmkit_common::CHARS_PER_TOKEN),
    )?;
    // echo a one-line identity of the page (useful: <title> lands on the first line)
    if !first_line.is_empty() && !first_line.starts_with("<!--") {
        writeln!(out, "title/first-line: {}", first_line.trim())?;
    }
    writeln!(out)?;
    write!(out, "{window}")?;

    if !window.ends_with('\n') {
        writeln!(out)?;
    }
    if omitted_chars > 0 {
        let next_from = from + kept_chars;
        writeln!(
            out,
            "\n… omitted {omitted_chars} of {} chars; continue with: tokfetch -f {} {}",
            total_chars, next_from, args.url
        )?;
    } else if from > 0 {
        writeln!(
            out,
            "\n(read from char {from}; {omitted_chars} chars remain unread before it — re-run with --from 0 to see them)"
        )?;
    }
    out.flush()?;

    let truncated = omitted_chars > 0;
    Ok((
        Summary {
            kept_lines: window.lines().count(),
            omitted_lines: 0,
            kept_chars,
        },
        truncated,
    ))
}

fn main() -> ExitCode {
    let args = match Args::parse() {
        Ok(a) => a,
        Err(e) => {
            eprintln!("tokfetch: {e}");
            return ExitCode::from(1);
        }
    };
    match run(&args) {
        Ok((_, truncated)) => {
            if truncated {
                ExitCode::from(4)
            } else {
                ExitCode::SUCCESS
            }
        }
        Err(e) => {
            eprintln!("tokfetch: {e}");
            if let Error::FetchFailed { .. } = e {
                ExitCode::from(3)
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
    fn html_to_markdown_strips_tags() {
        let md = html_to_markdown("<html><body><h1>Title</h1><p>Hello <b>world</b></p><pre>  code\n  line\n</pre></body></html>")
            .unwrap();
        assert!(md.contains("Title"));
        assert!(md.contains("Hello **world**") || md.contains("Hello world"));
        assert!(!md.contains("<b>"));
    }

    #[test]
    fn html_to_markdown_colds_blank_runs() {
        let md = html_to_markdown("<p>a</p>\n\n\n\n\n<p>b</p>").unwrap();
        assert!(!md.contains("\n\n\n"));
    }

    #[test]
    fn is_html_by_content_type_and_sniff() {
        assert!(is_html("text/html; charset=utf-8", ""));
        assert!(is_html("", "<!DOCTYPE html><html></html>"));
        assert!(!is_html("application/json", "{\"a\":1}"));
        assert!(!is_html("text/plain", "just words"));
    }

    #[test]
    fn preview_truncates_and_marks() {
        let p = preview("abcdefghij", 4);
        assert_eq!(p, "abcd…");
        assert_eq!(preview("abc", 10), "abc");
    }

    #[test]
    fn url_scheme_predicate() {
        let ok = |u: &str| u.starts_with("http://") || u.starts_with("https://");
        assert!(ok("https://x.com"));
        assert!(ok("http://x.com"));
        assert!(!ok("ftp://x.com"));
        assert!(!ok("javascript:alert(1)"));
    }
}
