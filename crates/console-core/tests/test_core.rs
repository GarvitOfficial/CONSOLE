use console_core::{
    FastLogParser, LogLevel, AnomalyDetector, CryptographicLedger, SecurityPolicy, PolicyVerdict
};

#[test]
fn test_simd_log_parser() {
    let parser = FastLogParser::default();
    let raw = "2026-10-23T11:45:10Z [ERROR] payment-service: Connection timeout to redis (latency=5020ms)";
    let record = parser.parse_line(raw).expect("Should parse");
    assert_eq!(record.level, LogLevel::Error);
    assert_eq!(record.service_id, "payment-service");
    assert_eq!(record.latency_ms, 5020.0);
    assert!(record.token_digest > 0);
}

#[test]
fn test_anomaly_detection_and_clustering() {
    let mut detector = AnomalyDetector::new();
    for i in 0..15 {
        detector.ingest_latency(20.0 + (i as f64) * 0.5);
    }
    // Outlier
    let is_spike = detector.ingest_latency(5400.0);
    assert!(is_spike, "5400ms should trigger z-score anomaly");

    detector.ingest_error(0xdeadbeef, "auth-service", "Token expired");
    detector.ingest_error(0xdeadbeef, "auth-service", "Token expired");
    let clusters = detector.top_clusters(5);
    assert_eq!(clusters.len(), 1);
    assert_eq!(clusters[0].occurrence_count, 2);
}

#[test]
fn test_cryptographic_audit_ledger() {
    let mut ledger = CryptographicLedger::new();
    ledger.append("exec_01", "create_doc", "{\"title\":\"Runbook\"}", "Success", None);
    ledger.append("exec_02", "edit_section", "{\"section\":\"Actions\"}", "Approved", Some("alexa"));
    assert!(ledger.verify_integrity(), "Merkle audit ledger must maintain cryptographic integrity");
}

#[test]
fn test_policy_gating() {
    let policy = SecurityPolicy::default();
    assert_eq!(
        policy.evaluate("create_doc", Some("architecture.md"), None),
        PolicyVerdict::Permit
    );
    assert!(matches!(
        policy.evaluate("edit_section", Some("runbook.md"), None),
        PolicyVerdict::RequireVoiceApproval { .. }
    ));
    assert!(matches!(
        policy.evaluate("create_doc", Some(".env.backup"), None),
        PolicyVerdict::Deny { .. }
    ));
}
