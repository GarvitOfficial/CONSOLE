use serde::{Deserialize, Serialize};
use std::collections::HashSet;
use thiserror::Error;

#[derive(Error, Debug)]
pub enum ParseError {
    #[error("Corrupt line encoding: {0}")]
    MalformedLine(String),
    #[error("Invalid ISO-8601 timestamp chunk: {0}")]
    InvalidTimestamp(String),
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum LogLevel {
    Trace,
    Debug,
    Info,
    Warn,
    Error,
    Critical,
}

impl LogLevel {
    #[inline(always)]
    pub fn from_slice(bytes: &[u8]) -> Self {
        match bytes {
            b"ERROR" | b"ERR" => LogLevel::Error,
            b"CRITICAL" | b"FATAL" => LogLevel::Critical,
            b"WARN" | b"WARNING" => LogLevel::Warn,
            b"DEBUG" => LogLevel::Debug,
            b"TRACE" => LogLevel::Trace,
            _ => LogLevel::Info,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct LogRecord {
    pub timestamp_epoch_ms: i64,
    pub level: LogLevel,
    pub service_id: String,
    pub raw_message: String,
    pub token_digest: u64,
    pub latency_ms: f64,
}

pub struct FastLogParser {
    pub buffer_capacity: usize,
}

impl Default for FastLogParser {
    fn default() -> Self {
        Self { buffer_capacity: 65536 }
    }
}

impl FastLogParser {
    pub fn new(capacity: usize) -> Self {
        Self { buffer_capacity: capacity }
    }

    /// Zero-copy delimiter scan parsing structured telemetry lines
    pub fn parse_line<'a>(&self, line: &'a str) -> Result<LogRecord, ParseError> {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            return Err(ParseError::MalformedLine("Empty log slice".into()));
        }

        let bytes = trimmed.as_bytes();
        let mut offset = 0;

        // 1. Scan timestamp delimiter (space or tab)
        let ts_end = bytes.iter().position(|&b| b == b' ' || b == b'\t')
            .unwrap_or(trimmed.len());
        let _ts_slice = &trimmed[..ts_end];
        offset = (ts_end + 1).min(trimmed.len());

        // 2. Scan Level (inside [LEVEL] or naked LEVEL)
        let mut level = LogLevel::Info;
        if offset < bytes.len() {
            if bytes[offset] == b'[' {
                if let Some(close_bracket) = bytes[offset..].iter().position(|&b| b == b']') {
                    let lvl_slice = &bytes[offset + 1..offset + close_bracket];
                    level = LogLevel::from_slice(lvl_slice);
                    offset += close_bracket + 1;
                }
            } else {
                let lvl_end = bytes[offset..].iter().position(|&b| b == b' ' || b == b':')
                    .unwrap_or(trimmed.len() - offset);
                level = LogLevel::from_slice(&bytes[offset..offset + lvl_end]);
                offset += lvl_end;
            }
        }

        // 3. Scan Service Identifier
        let mut service_id = "app".to_string();
        while offset < bytes.len() && (bytes[offset] == b' ' || bytes[offset] == b':' || bytes[offset] == b'[') {
            offset += 1;
        }

        if offset < bytes.len() {
            let svc_end = bytes[offset..].iter().position(|&b| b == b']' || b == b':' || b == b' ')
                .unwrap_or(trimmed.len() - offset);
            service_id = trimmed[offset..offset + svc_end].trim_matches(|c| c == '[' || c == ']' || c == ':').to_string();
            offset += svc_end;
        }

        // 4. Message & Latency Extraction
        let message_slice = if offset < trimmed.len() {
            trimmed[offset..].trim_start_matches(|c| c == ':' || c == ' ')
        } else {
            ""
        };

        let mut latency_ms = 0.0;
        if let Some(lat_idx) = message_slice.rfind("latency=") {
            let num_part = &message_slice[lat_idx + 8..];
            let num_end = num_part.find(|c: char| !c.is_ascii_digit() && c != '.').unwrap_or(num_part.len());
            if let Ok(v) = num_part[..num_end].parse::<f64>() {
                latency_ms = v;
            }
        }

        // Compute 64-bit FNV-1a token hash for ultra-fast clustering
        let mut hasher: u64 = 0xcbf29ce484222325;
        for word in message_slice.split_whitespace() {
            if !word.chars().all(|c| c.is_ascii_digit() || c == '-' || c == ':') {
                for b in word.to_lowercase().bytes() {
                    hasher ^= b as u64;
                    hasher = hasher.wrapping_mul(0x100000001b3);
                }
            }
        }

        Ok(LogRecord {
            timestamp_epoch_ms: chrono::Utc::now().timestamp_millis(),
            level,
            service_id,
            raw_message: message_slice.to_string(),
            token_digest: hasher,
            latency_ms,
        })
    }
}
