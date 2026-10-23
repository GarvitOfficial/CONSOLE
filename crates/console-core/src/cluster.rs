use serde::{Deserialize, Serialize};
use std::collections::HashMap;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ErrorCluster {
    pub cluster_id: String,
    pub signature_hash: u64,
    pub occurrence_count: usize,
    pub impacted_services: Vec<String>,
    pub sample_message: String,
}

#[derive(Debug, Clone, Default)]
pub struct OnlineStats {
    count: usize,
    mean: f64,
    m2: f64,
}

impl OnlineStats {
    /// Welford's algorithm for numerically stable variance in O(1) space
    pub fn update(&mut self, val: f64) {
        self.count += 1;
        let delta = val - self.mean;
        self.mean += delta / (self.count as f64);
        let delta2 = val - self.mean;
        self.m2 += delta * delta2;
    }

    pub fn variance(&self) -> f64 {
        if self.count < 2 {
            0.0
        } else {
            self.m2 / (self.count as f64 - 1.0)
        }
    }

    pub fn std_dev(&self) -> f64 {
        self.variance().sqrt()
    }

    pub fn z_score(&self, val: f64) -> f64 {
        let std = self.std_dev();
        if std == 0.0 {
            0.0
        } else {
            (val - self.mean) / std
        }
    }
}

pub struct AnomalyDetector {
    latency_stats: OnlineStats,
    error_rate_stats: OnlineStats,
    clusters: HashMap<u64, ErrorCluster>,
}

impl Default for AnomalyDetector {
    fn default() -> Self {
        Self::new()
    }
}

impl AnomalyDetector {
    pub fn new() -> Self {
        Self {
            latency_stats: OnlineStats::default(),
            error_rate_stats: OnlineStats::default(),
            clusters: HashMap::new(),
        }
    }

    pub fn ingest_latency(&mut self, latency_ms: f64) -> bool {
        let is_anomaly = self.latency_stats.count >= 10 && self.latency_stats.z_score(latency_ms) > 2.5;
        self.latency_stats.update(latency_ms);
        is_anomaly
    }

    pub fn ingest_error(&mut self, signature: u64, service: &str, message: &str) {
        let entry = self.clusters.entry(signature).or_insert_with(|| ErrorCluster {
            cluster_id: format!("cluster_{:x}", signature & 0xffff),
            signature_hash: signature,
            occurrence_count: 0,
            impacted_services: Vec::new(),
            sample_message: message.to_string(),
        });

        entry.occurrence_count += 1;
        if !entry.impacted_services.iter().any(|s| s == service) {
            entry.impacted_services.push(service.to_string());
        }
    }

    pub fn top_clusters(&self, limit: usize) -> Vec<ErrorCluster> {
        let mut list: Vec<_> = self.clusters.values().cloned().collect();
        list.sort_by(|a, b| b.occurrence_count.cmp(&a.occurrence_count));
        list.truncate(limit);
        list
    }
}
