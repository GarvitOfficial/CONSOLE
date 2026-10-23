from __future__ import annotations
import math
import re
from collections import defaultdict
from typing import Any, Dict, List, Optional, Set, Tuple
from console.db import get_connection

def tokenize_message(msg: str) -> Set[str]:
    # Normalize message by removing uuid, hex, digits, timestamps, urls
    text = re.sub(r"[a-fA-F0-9]{8}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{12}", "<UUID>", msg)
    text = re.sub(r"0x[a-fA-F0-9]+", "<HEX>", text)
    text = re.sub(r"\b\d+\b", "<NUM>", text)
    tokens = set(re.findall(r"\b[a-zA-Z_<>]{2,}\b", text.lower()))
    return tokens

def jaccard_similarity(set_a: Set[str], set_b: Set[str]) -> float:
    if not set_a and not set_b:
        return 1.0
    intersection = len(set_a.intersection(set_b))
    union = len(set_a.union(set_b))
    return intersection / union if union > 0 else 0.0

def calculate_mean_std(values: List[float]) -> Tuple[float, float]:
    if not values:
        return 0.0, 0.0
    mean = sum(values) / len(values)
    variance = sum((x - mean) ** 2 for x in values) / len(values)
    return mean, math.sqrt(variance)

class LogAnalyzer:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path

    def _fetch_logs(self, limit: int = 5000, time_range: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            query = "SELECT id, timestamp, level, service, message, latency_ms FROM logs"
            params: List[Any] = []
            if time_range:
                query += " WHERE timestamp LIKE ?"
                params.append(f"{time_range}%")
            query += " ORDER BY id ASC LIMIT ?"
            params.append(limit)
            cur = conn.execute(query, params)
            return [dict(r) for r in cur.fetchall()]
        finally:
            conn.close()

    def detect_anomalies(self) -> Dict[str, Any]:
        logs = self._fetch_logs(limit=10000)
        if not logs:
            return {
                "total_logs": 0,
                "anomalies_detected": False,
                "error_spikes": [],
                "repeated_errors": [],
                "latency_outliers": [],
            }

        # 1. Error Spikes (1-minute bucket count with z-score)
        error_buckets: Dict[str, int] = defaultdict(int)
        for log in logs:
            if log["level"] in ("ERROR", "CRITICAL"):
                # Bucket by YYYY-MM-DDTHH:MM
                bucket = log["timestamp"][:16] if len(log["timestamp"]) >= 16 else log["timestamp"]
                error_buckets[bucket] += 1

        error_spikes = []
        if error_buckets:
            counts = list(error_buckets.values())
            mean_errors, std_errors = calculate_mean_std(counts)
            threshold = mean_errors + 1.5 * std_errors
            for bucket, count in sorted(error_buckets.items()):
                z_score = (count - mean_errors) / std_errors if std_errors > 0 else (2.0 if count >= 3 else 0.0)
                if count >= 3 and (std_errors == 0.0 or count >= threshold or z_score >= 1.5):
                    error_spikes.append(
                        {
                            "time_window": bucket,
                            "error_count": count,
                            "baseline_mean": round(mean_errors, 2),
                            "z_score": round(z_score, 2),
                            "severity": "CRITICAL" if z_score >= 2.0 or count >= 5 else "HIGH",
                        }
                    )

        # 2. Repeated Errors
        error_freq: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"count": 0, "services": set(), "sample": ""})
        for log in logs:
            if log["level"] in ("ERROR", "CRITICAL"):
                # Normalized key
                norm = re.sub(r"\b\d+\b", "<N>", log["message"])
                norm = re.sub(r"[a-fA-F0-9]{8,}", "<ID>", norm)[:120]
                error_freq[norm]["count"] += 1
                error_freq[norm]["services"].add(log["service"])
                error_freq[norm]["sample"] = log["message"]

        repeated_errors = []
        for norm_key, data in error_freq.items():
            if data["count"] >= 3:
                repeated_errors.append(
                    {
                        "pattern": norm_key,
                        "sample": data["sample"],
                        "occurrences": data["count"],
                        "affected_services": list(data["services"]),
                    }
                )
        repeated_errors.sort(key=lambda x: x["occurrences"], reverse=True)

        # 3. Latency Outliers
        latencies = [l["latency_ms"] for l in logs if l.get("latency_ms") and l["latency_ms"] > 0]
        latency_outliers = []
        if latencies:
            lat_mean, lat_std = calculate_mean_std(latencies)
            for log in logs:
                lat = log.get("latency_ms") or 0.0
                if lat > 0:
                    z = (lat - lat_mean) / lat_std if lat_std > 0 else 0.0
                    if z >= 2.2 or lat >= 2500.0:
                        latency_outliers.append(
                            {
                                "id": log["id"],
                                "timestamp": log["timestamp"],
                                "service": log["service"],
                                "latency_ms": lat,
                                "baseline_mean_ms": round(lat_mean, 2),
                                "z_score": round(z, 2),
                                "message": log["message"],
                            }
                        )

        has_anomalies = bool(error_spikes or repeated_errors or latency_outliers)
        return {
            "total_logs_analyzed": len(logs),
            "anomalies_detected": has_anomalies,
            "error_spikes_count": len(error_spikes),
            "error_spikes": error_spikes,
            "repeated_errors_count": len(repeated_errors),
            "repeated_errors": repeated_errors[:10],
            "latency_outliers_count": len(latency_outliers),
            "latency_outliers": latency_outliers[:10],
        }

    def error_cluster(self) -> List[Dict[str, Any]]:
        logs = self._fetch_logs(limit=5000)
        error_logs = [l for l in logs if l["level"] in ("ERROR", "CRITICAL", "WARN")]
        if not error_logs:
            return []

        clusters: List[Dict[str, Any]] = []

        for log in error_logs:
            msg = log["message"]
            tokens = tokenize_message(msg)
            matched_cluster = None

            for cluster in clusters:
                sim = jaccard_similarity(tokens, cluster["token_set"])
                if sim >= 0.45:
                    matched_cluster = cluster
                    break

            if matched_cluster:
                matched_cluster["count"] += 1
                matched_cluster["last_seen"] = log["timestamp"]
                matched_cluster["services"].add(log["service"])
                if len(matched_cluster["sample_messages"]) < 3 and msg not in matched_cluster["sample_messages"]:
                    matched_cluster["sample_messages"].append(msg)
                # Expand token set slightly
                matched_cluster["token_set"] = matched_cluster["token_set"].union(tokens)
            else:
                clusters.append(
                    {
                        "template": re.sub(r"\b\d+\b", "<N>", msg)[:140],
                        "count": 1,
                        "first_seen": log["timestamp"],
                        "last_seen": log["timestamp"],
                        "token_set": tokens,
                        "services": {log["service"]},
                        "sample_messages": [msg],
                    }
                )

        results = []
        for idx, c in enumerate(sorted(clusters, key=lambda x: x["count"], reverse=True), 1):
            results.append(
                {
                    "cluster_id": f"cluster_{idx}",
                    "template": c["template"],
                    "count": c["count"],
                    "first_seen": c["first_seen"],
                    "last_seen": c["last_seen"],
                    "affected_services": sorted(list(c["services"])),
                    "sample_messages": c["sample_messages"],
                }
            )
        return results

    def explain_incident(self, time_range: Optional[str] = None) -> Dict[str, Any]:
        anomalies = self.detect_anomalies()
        clusters = self.error_cluster()

        if not anomalies["anomalies_detected"] and not clusters:
            return {
                "headline": "All Systems Nominal",
                "summary": "No operational anomalies or error clusters detected in the current log telemetry.",
                "root_cause_hypothesis": "N/A",
                "impacted_services": [],
                "recommended_actions": ["Continue routine telemetry monitoring."],
            }

        # Identify most impacted services
        impacted_services = set()
        for c in clusters:
            impacted_services.update(c.get("affected_services", []))
        for o in anomalies.get("latency_outliers", []):
            impacted_services.add(o["service"])

        top_cluster = clusters[0] if clusters else None
        top_spike = anomalies["error_spikes"][0] if anomalies["error_spikes"] else None

        # Build human-readable headline
        svc_str = ", ".join(sorted(impacted_services)) if impacted_services else "core infrastructure"
        if top_spike:
            headline = f"Incident Alert: Error spike in [{svc_str}] at {top_spike['time_window']} (z-score: {top_spike['z_score']})"
        else:
            headline = f"Degraded Performance Detected across [{svc_str}]"

        # Formulate root cause hypothesis
        if top_cluster:
            hypothesis = (
                f"High recurrence of '{top_cluster['template']}' ({top_cluster['count']} occurrences) "
                f"targeting {', '.join(top_cluster['affected_services'])}."
            )
        elif anomalies["latency_outliers"]:
            slowest = max(anomalies["latency_outliers"], key=lambda x: x["latency_ms"])
            hypothesis = f"Elevated latency outlier of {slowest['latency_ms']}ms in {slowest['service']}."
        else:
            hypothesis = "Intermittent service timeouts and transient error bursts."

        # Recommended actions for voice assistant / operator
        recommended = []
        if any("payment" in s.lower() for s in impacted_services):
            recommended.append("Check payment gateway circuit breakers and merchant bank webhooks.")
        if any("database" in str(top_cluster).lower() or "timeout" in str(top_cluster).lower() for _ in [1]):
            recommended.append("Inspect connection pool utilization and query locks on primary database.")
        if anomalies["latency_outliers"]:
            recommended.append("Scale worker replica count to absorb transient load spike.")
        recommended.append("Review recent configuration changes and active audit traces.")

        summary_narrative = (
            f"{headline}. Log analysis identified {anomalies['error_spikes_count']} error spike windows, "
            f"{len(clusters)} distinct error clusters, and {anomalies['latency_outliers_count']} latency outliers. "
            f"Primary anomaly vector: {hypothesis}"
        )

        return {
            "headline": headline,
            "summary": summary_narrative,
            "root_cause_hypothesis": hypothesis,
            "impacted_services": sorted(list(impacted_services)),
            "top_error_clusters": clusters[:3],
            "spikes_detected": anomalies["error_spikes"][:3],
            "recommended_actions": recommended,
        }
