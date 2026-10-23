use serde::{Deserialize, Serialize};
use std::collections::HashSet;

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub enum PolicyVerdict {
    Permit,
    RequireVoiceApproval { prompt: String },
    Deny { reason: String },
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SecurityPolicy {
    pub require_approval_tools: HashSet<String>,
    pub restricted_substrings: Vec<String>,
    pub max_batch_size: usize,
}

impl Default for SecurityPolicy {
    fn default() -> Self {
        let mut require = HashSet::new();
        require.insert("edit_section".to_string());
        require.insert("delete_task".to_string());
        require.insert("drop_logs".to_string());

        Self {
            require_approval_tools: require,
            restricted_substrings: vec![
                ".env".to_string(),
                "credentials".to_string(),
                "passwords".to_string(),
            ],
            max_batch_size: 10000,
        }
    }
}

impl SecurityPolicy {
    pub fn evaluate(&self, tool: &str, target_path: Option<&str>, batch_size: Option<usize>) -> PolicyVerdict {
        // 1. Static parameter boundary checks
        if let Some(sz) = batch_size {
            if sz > self.max_batch_size {
                return PolicyVerdict::Deny {
                    reason: format!("Batch size {} exceeds hard ceiling of {}", sz, self.max_batch_size),
                };
            }
        }

        // 2. Restricted token detection
        if let Some(path) = target_path {
            let lower = path.to_lowercase();
            for restricted in &self.restricted_substrings {
                if lower.contains(restricted) {
                    return PolicyVerdict::Deny {
                        reason: format!("Access to restricted token '{}' is blocked by security policy", restricted),
                    };
                }
            }
        }

        // 3. Sensitive tool gating
        if self.require_approval_tools.contains(tool) {
            return PolicyVerdict::RequireVoiceApproval {
                prompt: format!("Tool '{}' requires explicit operator approval before state mutation.", tool),
            };
        }

        PolicyVerdict::Permit
    }
}
