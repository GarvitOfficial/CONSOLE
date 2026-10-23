//! Console Core: High-Performance Native Subsystem
//!
//! Provides zero-copy log stream parsing, MinHash token clustering,
//! cryptographic SHA-256 audit block hashing, and zero-allocation policy gating.

pub mod simd_parser;
pub mod cluster;
pub mod audit_chain;
pub mod policy;

pub use simd_parser::{LogRecord, LogLevel, FastLogParser};
pub use cluster::{ErrorCluster, AnomalyDetector, OnlineStats};
pub use audit_chain::{AuditBlock, CryptographicLedger};
pub use policy::{SecurityPolicy, PolicyVerdict};

/// Version identifier of the native core acceleration crate
pub const CORE_VERSION: &str = env!("CARGO_PKG_VERSION");
