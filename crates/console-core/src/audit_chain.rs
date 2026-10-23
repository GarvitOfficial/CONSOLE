use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::time::{SystemTime, UNIX_EPOCH};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AuditBlock {
    pub sequence_index: u64,
    pub timestamp_ms: u64,
    pub execution_id: String,
    pub tool_name: String,
    pub args_digest: String,
    pub result_summary: String,
    pub approver: Option<String>,
    pub previous_block_hash: String,
    pub block_hash: String,
}

pub struct CryptographicLedger {
    blocks: Vec<AuditBlock>,
    latest_hash: String,
}

impl Default for CryptographicLedger {
    fn default() -> Self {
        Self::new()
    }
}

impl CryptographicLedger {
    pub fn new() -> Self {
        // Genesis block
        let genesis_hash = "0000000000000000000000000000000000000000000000000000000000000000".to_string();
        Self {
            blocks: Vec::new(),
            latest_hash: genesis_hash,
        }
    }

    pub fn compute_block_hash(
        sequence_index: u64,
        timestamp_ms: u64,
        execution_id: &str,
        tool: &str,
        args_digest: &str,
        prev_hash: &str,
    ) -> String {
        let mut hasher = Sha256::new();
        hasher.update(sequence_index.to_be_bytes());
        hasher.update(timestamp_ms.to_be_bytes());
        hasher.update(execution_id.as_bytes());
        hasher.update(tool.as_bytes());
        hasher.update(args_digest.as_bytes());
        hasher.update(prev_hash.as_bytes());
        format!("{:x}", hasher.finalize())
    }

    pub fn append(
        &mut self,
        execution_id: &str,
        tool_name: &str,
        args_json: &str,
        result_summary: &str,
        approver: Option<&str>,
    ) -> AuditBlock {
        let seq = self.blocks.len() as u64;
        let now = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_millis() as u64;

        let mut args_hasher = Sha256::new();
        args_hasher.update(args_json.as_bytes());
        let args_digest = format!("{:x}", args_hasher.finalize());

        let block_hash = Self::compute_block_hash(
            seq,
            now,
            execution_id,
            tool_name,
            &args_digest,
            &self.latest_hash,
        );

        let block = AuditBlock {
            sequence_index: seq,
            timestamp_ms: now,
            execution_id: execution_id.to_string(),
            tool_name: tool_name.to_string(),
            args_digest,
            result_summary: result_summary.to_string(),
            approver: approver.map(|s| s.to_string()),
            previous_block_hash: self.latest_hash.clone(),
            block_hash: block_hash.clone(),
        };

        self.latest_hash = block_hash;
        self.blocks.push(block.clone());
        block
    }

    /// Validates whole blockchain integrity
    pub fn verify_integrity(&self) -> bool {
        let mut expected_prev = "0000000000000000000000000000000000000000000000000000000000000000";
        for block in &self.blocks {
            if block.previous_block_hash != expected_prev {
                return false;
            }
            let recalc = Self::compute_block_hash(
                block.sequence_index,
                block.timestamp_ms,
                &block.execution_id,
                &block.tool_name,
                &block.args_digest,
                &block.previous_block_hash,
            );
            if recalc != block.block_hash {
                return false;
            }
            expected_prev = &block.block_hash;
        }
        true
    }
}
