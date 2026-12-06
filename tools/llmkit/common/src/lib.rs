//! Shared building blocks for the llmkit token-saving CLIs.
//!
//! Every tool in this workspace follows one contract:
//!
//! * the input is large, the output is bounded, and the tool says exactly what it dropped;
//! * the report is written to stdout, ready to land in a model context as-is;
//! * diagnostics and usage errors go to stderr;
//! * exit code `0` means the output is complete, `4` means it is truncated but valid,
//!   and `1` means an error (nothing useful on stdout).
#![cfg_attr(test, allow(clippy::unwrap_used, clippy::expect_used))]

use std::fmt;

/// Average bytes per token used for the `≈ N tokens` estimates (English text).
pub const CHARS_PER_TOKEN: usize = 3;

/// Budget bounding what a tool prints.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Budget {
    /// Maximum characters of content to print.
    pub chars: usize,
    /// Maximum lines to print.
    pub lines: usize,
}

impl Budget {
    /// Both bounds must be positive; a zero budget is a caller bug.
    pub fn new(chars: usize, lines: usize) -> Result<Self, Error> {
        if chars == 0 {
            return Err(Error::Usage("--budget-chars must be > 0".to_string()));
        }
        if lines == 0 {
            return Err(Error::Usage("--budget-lines must be > 0".to_string()));
        }
        Ok(Self { chars, lines })
    }
}

/// What a bounded reader kept and dropped.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Summary {
    /// Lines actually printed.
    pub kept_lines: usize,
    /// Lines in the window that were not printed.
    pub omitted_lines: usize,
    /// Characters of content printed.
    pub kept_chars: usize,
}

impl Summary {
    pub fn complete(&self) -> bool {
        self.omitted_lines == 0
    }

    /// Rough token estimate for the printed content.
    pub fn est_tokens(&self) -> usize {
        self.kept_chars.div_ceil(CHARS_PER_TOKEN)
    }
}

/// One-line footer shared by all tools so the model always learns what it did not see.
pub fn omitted_note(omitted_lines: usize, kept_lines: usize) -> String {
    format!(
        "… omitted {omitted_lines} of {total} window lines (kept {kept_lines}) — widen --budget-chars/--budget-lines or re-read the gap",
        total = kept_lines + omitted_lines
    )
}

/// Errors shared by every tool.
#[derive(Debug, thiserror::Error)]
pub enum Error {
    #[error("path not found: {0}")]
    NotFound(String),
    #[error("is a directory: {0}")]
    IsDirectory(String),
    #[error("binary file (NUL byte in first 8 KiB): {0}")]
    Binary(String),
    #[error("{0}")]
    Usage(String),
    #[error("I/O error: {0}")]
    Io(#[from] std::io::Error),
    #[error("fetch failed for {url}: {status}")]
    FetchFailed { url: String, status: String },
}

impl fmt::Display for Budget {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}c x {}l", self.chars, self.lines)
    }
}

/// Returns `true` when the first `limit` bytes contain a NUL byte.
pub fn looks_binary(bytes: &[u8], limit: usize) -> bool {
    bytes.iter().take(limit).any(|&b| b == 0)
}

/// Split UTF-8 bytes into lines for the line-numbered output of the CLI tools.
///
/// * `"\r\n"` line endings are stripped of the `\r`.
/// * An empty line in the middle of a file is a real (empty) line and keeps its number.
/// * A trailing newline at EOF does not open an extra empty line.
/// * An empty slice yields zero lines.
pub fn split_lines(bytes: &[u8]) -> Vec<&str> {
    let s = std::str::from_utf8(bytes).unwrap_or_default();
    let mut lines: Vec<&str> = Vec::new();
    for line in s.split('\n') {
        lines.push(line.strip_suffix('\r').unwrap_or(line));
    }
    if lines.last() == Some(&"") {
        lines.pop();
    }
    lines
}
